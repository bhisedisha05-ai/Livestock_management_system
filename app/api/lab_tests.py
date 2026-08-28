from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.lab_tests import LabTest
from app.models.user import User
from app.models.animals import Animal
from app.schemas.animals import AnimalResponse

from app.schemas.lab_testing import (
    LabTestCreate,
    LabTestUpdate,
    LabTestResponse,
    SafetyStatusResponse,
)

from app.services.lab_test_service import (
    get_owned_animal,
    get_lab_test_owned,
    create_lab_test,
    refresh_lab_test_safety,
    update_lab_test,
    delete_lab_test,
    get_safety_status,
)

from app.services.notification_service import AlertService

from app.utils.dependecies import get_current_user


router = APIRouter( prefix="/lab-tests",
    tags=["Lab Testing & Safety"]
)


# ---------------------------------------------------------
# 1. CREATE LAB TEST
# ---------------------------------------------------------

@router.post(
    "/animals/{animal_id}/lab-tests",
    response_model=LabTestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_animal_lab_test(
    animal_id: int,
    payload: LabTestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    animal = get_owned_animal(
        db=db,
        animal_id=animal_id,
        current_user=current_user,
    )

    lab_test, treatment, medicine = create_lab_test(
        db=db,
        animal=animal,
        treatment_id=payload.treatment_id,
        measured_residue_level=payload.measured_residue_level,
        test_date=payload.test_date,
        current_user=current_user,
    )

    # Alert only after successful DB commit.
    if not lab_test.is_safe:
        alert_service = AlertService()  
        alert_service.send_unsafe_residue_alert(
            user=animal.user,
            animal_id=animal.animal_id,
            test_id=lab_test.test_id,
            measured_residue=lab_test.measured_residue_level,
            mrl_limit=medicine.mrl_limit_mg_kg,
        )

    return lab_test


# ---------------------------------------------------------
# 2. LIST ANIMAL LAB TESTS
# ---------------------------------------------------------

@router.get(
    "/animals/{animal_id}/lab-tests",
    response_model=list[LabTestResponse],
)
def get_animal_lab_tests(
    animal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    animal = get_owned_animal(
        db=db,
        animal_id=animal_id,
        current_user=current_user,
    )

    tests = (
        db.query(LabTest)
        .filter(LabTest.animal_id == animal.animal_id)
        .order_by(
            LabTest.test_date.desc(),
            LabTest.test_id.desc(),
        )
        .all()
    )

    # Recalculate stored safety snapshots.
    for test in tests:
        refresh_lab_test_safety(
            db=db,
            lab_test=test,
        )

    db.commit()

    return tests

# ---------------------------------------------------------
# 4. UPDATE LAB TEST
# ---------------------------------------------------------

@router.put(
    "/lab-tests/{test_id}",
    response_model=LabTestResponse,
)
def update_lab_test_result(
    test_id: int,
    payload: LabTestUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lab_test, animal = get_lab_test_owned(
        db=db,
        test_id=test_id,
        current_user=current_user,
    )

    # Important:
    # explicit null treatment_id should NOT remove the treatment.
    # Existing treatment remains the source for MRL.
    update_data = payload.model_dump(
        exclude_unset=True,
    )

    lab_test_result, treatment, medicine = update_lab_test(
        db=db,
        lab_test=lab_test,
        treatment_id=update_data.get("treatment_id"),
        measured_residue_level=update_data.get(
            "measured_residue_level"
        ),
        test_date=update_data.get("test_date"),
    )

    # Alert whenever resulting state is unsafe.
    if not lab_test_result.is_safe:
        alert_service = AlertService()
        alert_service.send_unsafe_residue_alert(
            user=animal.user,
            animal_id=animal.animal_id,
            test_id=lab_test_result.test_id,
            measured_residue=lab_test_result.measured_residue_level,
            mrl_limit=medicine.mrl_limit_mg_kg,
        )

    return lab_test_result


# ---------------------------------------------------------
# 5. DELETE LAB TEST
# ---------------------------------------------------------

@router.delete(
    "/lab-tests/{test_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_lab_test_result(
    test_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lab_test, animal = get_lab_test_owned(
        db=db,
        test_id=test_id,
        current_user=current_user,
    )

    delete_lab_test(
        db=db,
        lab_test=lab_test,
    )

    return None


# ---------------------------------------------------------
# 6. SAFETY STATUS
# ---------------------------------------------------------

@router.get(
    "/animals/{animal_id}/safety-status",
    response_model=SafetyStatusResponse,
)
def animal_safety_status(
    animal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    animal = get_owned_animal(
        db=db,
        animal_id=animal_id,
        current_user=current_user,
    )

    result = get_safety_status(
        db=db,
        animal=animal,
    )

    return result



@router.get(
    "/users/{user_id}/animals-with-lab-tests",
    response_model=list[AnimalResponse],
)
def get_animals_with_lab_tests_for_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Ensure target user exists
    target = db.query(User).filter(User.user_id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    # Permission: owner or admin
    try:
        role_name = current_user.role.role_name.lower() if current_user.role else ""
    except Exception:
        role_name = ""
    if current_user.user_id != user_id and role_name != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")

    animals = (
        db.query(Animal)
        .join(LabTest, LabTest.animal_id == Animal.animal_id)
        .filter(Animal.user_id == user_id)
        .distinct()
        .all()
    )

    return [AnimalResponse.model_validate(a) for a in animals]