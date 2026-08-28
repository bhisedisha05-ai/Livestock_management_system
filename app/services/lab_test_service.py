from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.animals import Animal
from app.models.lab_tests import LabTest
from app.models.medicines import Medicine
from app.models.treatment_logs import TreatmentLog
from app.models.user import User


def get_owned_animal(
    db: Session,
    animal_id: int,
    current_user: User,
) -> Animal:

    animal = (
        db.query(Animal)
        .filter(Animal.animal_id == animal_id)
        .first()
    )

    if not animal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Animal not found",
        )

    if animal.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this animal",
        )

    return animal


def get_treatment_for_animal(
    db: Session,
    treatment_id: int,
    animal_id: int,
):
    treatment = (
        db.query(TreatmentLog)
        .filter(TreatmentLog.treatment_id == treatment_id)
        .first()
    )

    if not treatment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Treatment not found",
        )

    if treatment.animal_id != animal_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Treatment does not belong to this animal",
        )

    medicine = (
        db.query(Medicine)
        .filter(Medicine.medicine_id == treatment.medicine_id)
        .first()
    )

    if not medicine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medicine associated with treatment not found",
        )

    return treatment, medicine


def calculate_is_safe(
    measured_residue_level: Decimal,
    medicine: Medicine,
) -> bool:

    return (
        measured_residue_level
        <= Decimal(str(medicine.mrl_limit_mg_kg))
    )


def recalculate_safety(
    db: Session,
    lab_test: LabTest,
):
    if lab_test.treatment_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "treatment_id is required because the applicable "
                "MRL cannot be determined without a treatment."
            ),
        )

    treatment, medicine = get_treatment_for_animal(
        db=db,
        treatment_id=lab_test.treatment_id,
        animal_id=lab_test.animal_id,
    )

    lab_test.is_safe = calculate_is_safe(
        measured_residue_level=Decimal(
            str(lab_test.measured_residue_level)
        ),
        medicine=medicine,
    )

    return treatment, medicine


def create_lab_test(
    db: Session,
    animal: Animal,
    treatment_id: int,
    measured_residue_level: Decimal,
    test_date,
    current_user: User,
    test_type_id: int | None = None,
    
):
    treatment, medicine = get_treatment_for_animal(
        db=db,
        treatment_id=treatment_id,
        animal_id=animal.animal_id,
    )

    is_safe = calculate_is_safe(
        measured_residue_level,
        medicine,
    )

    lab_test = LabTest(
        animal_id=animal.animal_id,
        treatment_id=treatment.treatment_id,
        measured_residue_level=measured_residue_level,
        test_date=test_date or datetime.utcnow(),
        is_safe=is_safe,
        tested_by_user_id=current_user.user_id,
        test_type_id=test_type_id,
    )

    db.add(lab_test)

    try:
        db.commit()
        db.refresh(lab_test)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create lab test",
        )

    return lab_test, treatment, medicine


def get_lab_test_owned(
    db: Session,
    test_id: int,
    current_user: User,
):
    lab_test = (
        db.query(LabTest)
        .filter(LabTest.test_id == test_id)
        .first()
    )

    if not lab_test:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lab test not found",
        )

    animal = (
        db.query(Animal)
        .filter(Animal.animal_id == lab_test.animal_id)
        .first()
    )

    if not animal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Animal not found",
        )

    if animal.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this lab test",
        )

    return lab_test, animal


def refresh_lab_test_safety(
    db: Session,
    lab_test: LabTest,
):
    treatment, medicine = recalculate_safety(
        db=db,
        lab_test=lab_test,
    )

    return treatment, medicine


def update_lab_test(
    db: Session,
    lab_test: LabTest,
    treatment_id=None,
    measured_residue_level=None,
    test_date=None,
):
    if treatment_id is not None:
        treatment, medicine = get_treatment_for_animal(
            db=db,
            treatment_id=treatment_id,
            animal_id=lab_test.animal_id,
        )

        lab_test.treatment_id = treatment.treatment_id

    if measured_residue_level is not None:
        lab_test.measured_residue_level = measured_residue_level

    if test_date is not None:
        lab_test.test_date = test_date

    # Always recalculate from current treatment + medicine.
    treatment, medicine = recalculate_safety(
        db=db,
        lab_test=lab_test,
    )

    try:
        db.commit()
        db.refresh(lab_test)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update lab test",
        )

    return lab_test, treatment, medicine


def delete_lab_test(
    db: Session,
    lab_test: LabTest,
):
    try:
        db.delete(lab_test)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete lab test",
        )


def get_safety_status(
    db: Session,
    animal: Animal,
):
    now = datetime.utcnow()

    latest_test = (
        db.query(LabTest)
        .filter(LabTest.animal_id == animal.animal_id)
        .order_by(LabTest.test_date.desc(), LabTest.test_id.desc())
        .first()
    )

    # No lab result: check withdrawal independently.
    if not latest_test:
        active_treatment = (
            db.query(TreatmentLog)
            .filter(
                TreatmentLog.animal_id == animal.animal_id,
                TreatmentLog.withdrawal_end_date > now,
            )
            .order_by(TreatmentLog.withdrawal_end_date.desc())
            .first()
        )

        if active_treatment:
            return {
                "animal_id": animal.animal_id,
                "is_safe": False,
                "latest_test_id": None,
                "latest_test_date": None,
                "measured_residue_level": None,
                "applicable_mrl_limit": None,
                "withdrawal_active": True,
                "withdrawal_end_date": active_treatment.withdrawal_end_date,
                "status": "WITHDRAWAL_ACTIVE",
                "reason": "Animal is currently within an active withdrawal period.",
            }

        return {
            "animal_id": animal.animal_id,
            "is_safe": False,
            "latest_test_id": None,
            "latest_test_date": None,
            "measured_residue_level": None,
            "applicable_mrl_limit": None,
            "withdrawal_active": False,
            "withdrawal_end_date": None,
            "status": "NO_LAB_RESULT",
            "reason": "No lab test result is available for this animal.",
        }

    # Recalculate using Medicine as source of truth.
    treatment, medicine = recalculate_safety(
        db=db,
        lab_test=latest_test,
    )

    measured = Decimal(str(latest_test.measured_residue_level))
    mrl = Decimal(str(medicine.mrl_limit_mg_kg))

    residue_safe = measured <= mrl

    withdrawal_active = (
        treatment.withdrawal_end_date is not None
        and treatment.withdrawal_end_date > now
    )

    if not residue_safe:
        status_value = "UNSAFE_RESIDUE"
        reason = (
            f"Measured residue {measured} mg/kg exceeds "
            f"applicable MRL {mrl} mg/kg."
        )
        overall_safe = False

    elif withdrawal_active:
        status_value = "WITHDRAWAL_ACTIVE"
        reason = "Residue is within MRL, but withdrawal period is still active."
        overall_safe = False

    else:
        status_value = "SAFE"
        reason = "Residue is within MRL and no withdrawal period is active."
        overall_safe = True

    # Keep DB snapshot synchronized.
    latest_test.is_safe = residue_safe
    db.commit()

    return {
        "animal_id": animal.animal_id,
        "is_safe": overall_safe,
        "latest_test_id": latest_test.test_id,
        "latest_test_date": latest_test.test_date,
        "measured_residue_level": measured,
        "applicable_mrl_limit": mrl,
        "withdrawal_active": withdrawal_active,
        "withdrawal_end_date": treatment.withdrawal_end_date,
        "status": status_value,
        "reason": reason,
    }