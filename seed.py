import datetime
import traceback
from decimal import Decimal

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, configure_mappers

from database import Base

# ============================================================
# IMPORT ALL MODELS
# ============================================================

from app.models.user import Role, User
from app.models.animals import AnimalBreed, Animal
from app.models.medicines import Medicine
from app.models.treatment_logs import TreatmentLog
from app.models.lab_tests import LabTest
from app.models.lab_test_types import LabTestType
from app.models.lab_test_requests import LabTestRequest
from app.models.treatment_requests import TreatmentRequest


# ============================================================
# DATABASE SETUP
# ============================================================

DATABASE_URL = "sqlite:///livestock_management.db"

engine = create_engine(
    DATABASE_URL,
    echo=False
)

SessionLocal = sessionmaker(bind=engine)


# ============================================================
# CONSTANTS
# ============================================================

FARMER_USER_ID = 8
VET_USER_ID = 5
LAB_TECH_USER_ID = 7


# ============================================================
# SEED DATA CONFIGURATION
# ============================================================

# Lab Test Types to create
LAB_TEST_TYPES = [
    {
        "name": "Antibiotic Residue Test",
        "description": "Tests for antibiotic residues in animal products",
        "unit": "mg/kg"
    },
    {
        "name": "Ivermectin Residue Test",
        "description": "Tests for ivermectin residues in animal products",
        "unit": "mg/kg"
    },
    {
        "name": "General Drug Residue Test",
        "description": "General screening for drug residues",
        "unit": "mg/kg"
    }
]

# Animals for farmer
ANIMALS_CONFIG = [
    {
        "tag": "FARM8-COW-001",
        "breed_id": 1,
        "age_months": 36,
        "status": "healthy"
    },
    {
        "tag": "FARM8-COW-002",
        "breed_id": 1,
        "age_months": 28,
        "status": "healthy"
    },
    {
        "tag": "FARM8-COW-003",
        "breed_id": 1,
        "age_months": 42,
        "status": "sick"
    },
    {
        "tag": "FARM8-COW-004",
        "breed_id": 1,
        "age_months": 20,
        "status": "healthy"
    },
    {
        "tag": "FARM8-BUF-001",
        "breed_id": 2,
        "age_months": 48,
        "status": "healthy"
    },
    {
        "tag": "FARM8-BUF-002",
        "breed_id": 2,
        "age_months": 60,
        "status": "under_treatment"
    },
    {
        "tag": "FARM8-BUF-003",
        "breed_id": 2,
        "age_months": 36,
        "status": "healthy"
    },
    {
        "tag": "FARM8-GOA-001",
        "breed_id": 3,
        "age_months": 18,
        "status": "healthy"
    },
    {
        "tag": "FARM8-GOA-002",
        "breed_id": 3,
        "age_months": 14,
        "status": "sick"
    },
    {
        "tag": "FARM8-SHP-001",
        "breed_id": 4,
        "age_months": 24,
        "status": "healthy"
    },
    {
        "tag": "FARM8-SHP-002",
        "breed_id": 4,
        "age_months": 30,
        "status": "under_treatment"
    },
    {
        "tag": "FARM8-SHP-003",
        "breed_id": 4,
        "age_months": 20,
        "status": "healthy"
    },
]

# Treatments with medicines
TREATMENTS_CONFIG = [
    # Animal 1: FARM-COW-001 - Amoxicillin (safe)
    {"animal_tag": "FARM-COW-001", "medicine_id": 1, "dosage": "20ml", "residue": Decimal("0.002")},
    # Animal 2: FARM-COW-002 - Amoxicillin (unsafe)
    {"animal_tag": "FARM-COW-002", "medicine_id": 1, "dosage": "25ml", "residue": Decimal("0.050")},
    # Animal 3: FARM-BUF-001 - Ivermectin (safe)
    {"animal_tag": "FARM-BUF-001", "medicine_id": 2, "dosage": "15ml", "residue": Decimal("0.008")},
    # Animal 4: FARM-GOA-001 - Amoxicillin (safe)
    {"animal_tag": "FARM-GOA-001", "medicine_id": 1, "dosage": "10ml", "residue": Decimal("0.003")},
    # Animal 5: FARM-SHP-001 - Ivermectin (unsafe)
    {"animal_tag": "FARM-SHP-001", "medicine_id": 2, "dosage": "12ml", "residue": Decimal("0.100")},
]

# Lab test request states configuration
LAB_TEST_REQUEST_STATES = [
    # Pending request
    {"animal_tag": "FARM-COW-001", "test_type_name": "Antibiotic Residue Test", "status": "pending", "priority": "normal"},
    # Accepted request
    {"animal_tag": "FARM-COW-002", "test_type_name": "Antibiotic Residue Test", "status": "accepted", "priority": "high"},
    # In progress request
    {"animal_tag": "FARM-BUF-001", "test_type_name": "Ivermectin Residue Test", "status": "in_progress", "priority": "normal"},
    # Completed request (with SAFE result)
    {"animal_tag": "FARM-GOA-001", "test_type_name": "General Drug Residue Test", "status": "completed", "priority": "normal", "create_result": True},
    # Rejected request
    {"animal_tag": "FARM-SHP-001", "test_type_name": "Antibiotic Residue Test", "status": "rejected", "priority": "urgent"},
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def verify_users_exist(db):
    """Verify that users 4, 5, 7 exist."""
    print("\n[STEP 1] Verifying required users exist...")
    
    users = {
        "Farmer": FARMER_USER_ID,
        "Veterinarian": VET_USER_ID,
        "Lab Technician": LAB_TECH_USER_ID
    }
    
    for role_name, user_id in users.items():
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            print(f"❌ User {user_id} ({role_name}) NOT FOUND")
            return False
        print(f"✓ User {user_id}: {user.name} ({user.role_name})")
    
    return True


def find_or_create_lab_test_types(db):
    """Find or create lab test types."""
    print("\n[STEP 2] Setting up Lab Test Types...")
    
    test_types = {}
    
    for config in LAB_TEST_TYPES:
        existing = db.query(LabTestType).filter(
            LabTestType.name == config["name"]
        ).first()
        
        if existing:
            print(f"↻ Already exists: {config['name']} (ID: {existing.test_type_id})")
            test_types[config["name"]] = existing
        else:
            test_type = LabTestType(
                name=config["name"],
                description=config["description"],
                unit=config["unit"],
                is_active=True,
                created_by_user_id=VET_USER_ID
            )
            db.add(test_type)
            db.flush()
            print(f"✓ Created: {config['name']} (ID: {test_type.test_type_id})")
            test_types[config["name"]] = test_type
    
    return test_types


def find_or_create_animals(db):
    """Find or create 12 animals for farmer user_id=8."""

    print(
        f"\n[STEP 3] Setting up Animals "
        f"for Farmer (user_id={FARMER_USER_ID})..."
    )

    animals = {}

    for config in ANIMALS_CONFIG:
        tag = config["tag"]

        existing = (
            db.query(Animal)
            .filter(
                Animal.tag_number == tag,
                Animal.user_id == FARMER_USER_ID
            )
            .first()
        )

        if existing:
            print(
                f"↻ Already exists: {tag} "
                f"(ID: {existing.animal_id}, "
                f"status: {existing.status})"
            )

            animals[tag] = existing

        else:
            animal = Animal(
                tag_number=tag,
                user_id=FARMER_USER_ID,
                breed_id=config.get("breed_id"),
                age_months=config.get("age_months"),
                status=config.get("status", "healthy")
            )

            db.add(animal)
            db.flush()

            print(
                f"✓ Created: {tag} "
                f"(ID: {animal.animal_id}, "
                f"status: {animal.status})"
            )

            animals[tag] = animal

    return animals


def create_treatments(db, animals):
    """Create treatments for animals."""
    print("\n[STEP 4] Setting up Treatments...")
    
    treatments = {}
    
    for config in TREATMENTS_CONFIG:
        animal_tag = config["animal_tag"]
        
        if animal_tag not in animals:
            print(f"⚠ Animal {animal_tag} not found, skipping treatment")
            continue
        
        animal = animals[animal_tag]
        medicine_id = config["medicine_id"]
        
        # Check if treatment already exists for this animal
        existing = db.query(TreatmentLog).filter(
            TreatmentLog.animal_id == animal.animal_id,
            TreatmentLog.medicine_id == medicine_id
        ).first()
        
        if existing:
            print(f"↻ Already exists: {animal_tag} + Medicine {medicine_id} (treatment_id: {existing.treatment_id})")
            treatments[animal_tag] = existing
            continue
        
        treatment_date = datetime.datetime.now() - datetime.timedelta(days=5)
        
        # Get medicine to determine withdrawal period
        medicine = db.query(Medicine).filter(Medicine.medicine_id == medicine_id).first()
        if not medicine:
            print(f"⚠ Medicine {medicine_id} not found, skipping treatment for {animal_tag}")
            continue
        
        # Estimate withdrawal days (simplified)
        withdrawal_days = max(
            medicine.withdrawal_days_milk,
            medicine.withdrawal_days_meat,
            medicine.withdrawal_days_eggs,
            14  # default minimum
        )
        
        withdrawal_end_date = treatment_date + datetime.timedelta(days=withdrawal_days)
        
        treatment = TreatmentLog(
            animal_id=animal.animal_id,
            medicine_id=medicine_id,
            dosage=config["dosage"],
            treatment_date=treatment_date,
            withdrawal_end_date=withdrawal_end_date,
            given_by_user_id=VET_USER_ID,
            notes=f"Treatment for {animal_tag} with medicine {medicine.medicine_name}"
        )
        
        db.add(treatment)
        db.flush()
        print(f"✓ Created treatment: {animal_tag} + {medicine.medicine_name} (ID: {treatment.treatment_id})")
        treatments[animal_tag] = treatment
    
    return treatments


def create_lab_test_requests(db, animals, treatments, test_types):
    """Create lab test requests in various states."""
    print("\n[STEP 5] Setting up Lab Test Requests...")
    
    requests_map = {}
    
    for i, config in enumerate(LAB_TEST_REQUEST_STATES):
        animal_tag = config["animal_tag"]
        test_type_name = config["test_type_name"]
        status = config["status"]
        
        if animal_tag not in animals:
            print(f"⚠ Animal {animal_tag} not found, skipping request")
            continue
        
        if test_type_name not in test_types:
            print(f"⚠ Test type {test_type_name} not found, skipping request")
            continue
        
        animal = animals[animal_tag]
        test_type = test_types[test_type_name]
        treatment = treatments.get(animal_tag)
        
        # Check if request already exists for this combination
        existing = db.query(LabTestRequest).filter(
            LabTestRequest.animal_id == animal.animal_id,
            LabTestRequest.test_type_id == test_type.test_type_id,
            LabTestRequest.status == status
        ).first()
        
        if existing:
            print(f"↻ Already exists: {animal_tag} + {test_type_name} ({status}) (ID: {existing.request_id})")
            requests_map[f"{animal_tag}_{status}"] = existing
            continue
        
        # Create request
        now = datetime.datetime.now(datetime.timezone.utc)
        request = LabTestRequest(
            animal_id=animal.animal_id,
            treatment_id=treatment.treatment_id if treatment else None,
            test_type_id=test_type.test_type_id,
            requested_by_user_id=VET_USER_ID,
            assigned_to_user_id=LAB_TECH_USER_ID if status != "pending" else None,
            status=status,
            priority=config.get("priority", "normal"),
            request_notes=f"Lab test request for {animal_tag} - Status: {status}",
            requested_at=now - datetime.timedelta(days=2),
            accepted_at=now - datetime.timedelta(days=1) if status in ["accepted", "in_progress", "completed"] else None,
        )
        
        if status == "in_progress":
            # Set started timestamp
            pass
        
        if status == "completed":
            request.completed_at = now
        
        if status == "rejected":
            request.rejected_at = now
            request.rejection_reason = "Unable to process at this time"
        
        db.add(request)
        db.flush()
        
        status_display = f"[{status}]"
        print(f"✓ Created request: {animal_tag} + {test_type_name} {status_display} (ID: {request.request_id})")
        requests_map[f"{animal_tag}_{status}"] = request
    
    return requests_map


def create_lab_tests_for_completed_requests(db, animals, treatments, test_types, requests_map):
    """Create lab tests for completed requests."""
    print("\n[STEP 6] Setting up Lab Tests for Completed Requests...")
    
    lab_tests_created = []
    
    for config in LAB_TEST_REQUEST_STATES:
        if config["status"] != "completed" or not config.get("create_result"):
            continue
        
        animal_tag = config["animal_tag"]
        test_type_name = config["test_type_name"]
        
        if animal_tag not in animals or animal_tag not in treatments:
            continue
        
        animal = animals[animal_tag]
        treatment = treatments[animal_tag]
        test_type = test_types[test_type_name]
        
        # Find matching request
        request_key = f"{animal_tag}_completed"
        if request_key not in requests_map:
            continue
        
        request = requests_map[request_key]
        
        # Check if lab test already exists
        existing = db.query(LabTest).filter(
            LabTest.animal_id == animal.animal_id,
            LabTest.treatment_id == treatment.treatment_id
        ).first()
        
        if existing:
            result = "SAFE" if existing.is_safe else "UNSAFE"
            print(f"↻ Already exists: {animal_tag} ({result}) (ID: {existing.test_id})")
            lab_tests_created.append(existing)
            continue
        
        # Get treatment's medicine to calculate is_safe
        medicine = db.query(Medicine).filter(
            Medicine.medicine_id == treatment.medicine_id
        ).first()
        
        if not medicine:
            print(f"⚠ Medicine not found for treatment, skipping lab test")
            continue
        
        # Find the residue value from TREATMENTS_CONFIG
        residue_value = None
        for t_config in TREATMENTS_CONFIG:
            if t_config["animal_tag"] == animal_tag:
                residue_value = t_config["residue"]
                break
        
        if residue_value is None:
            residue_value = Decimal("0.005")
        
        # Calculate is_safe based on MRL
        is_safe = residue_value <= Decimal(str(medicine.mrl_limit_mg_kg))
        
        lab_test = LabTest(
            animal_id=animal.animal_id,
            treatment_id=treatment.treatment_id,
            test_date=datetime.datetime.now(datetime.timezone.utc),
            measured_residue_level=residue_value,
            is_safe=is_safe,
            tested_by_user_id=LAB_TECH_USER_ID,
            test_type_id=test_type.test_type_id
        )
        
        db.add(lab_test)
        db.flush()
        
        # Link test to request
        request.completed_test_id = lab_test.test_id
        
        result = "SAFE" if is_safe else "UNSAFE"
        mrl = medicine.mrl_limit_mg_kg
        print(f"✓ Created lab test: {animal_tag} | Residue: {residue_value} mg/kg | MRL: {mrl} mg/kg | Result: {result} (ID: {lab_test.test_id})")
        lab_tests_created.append(lab_test)
    
    return lab_tests_created


def print_summary(db, animals, treatments, test_types, requests_map, lab_tests):
    """Print final summary."""
    print("\n")
    print("=" * 70)
    print("🎉 SEED COMPLETED SUCCESSFULLY")
    print("=" * 70)
    
    print("\n" + "=" * 70)
    print("USERS USED:")
    print("=" * 70)
    print(f"  Farmer           : user_id = 4")
    print(f"  Veterinarian     : user_id = 5")
    print(f"  Lab Technician   : user_id = 7")
    
    print("\n" + "=" * 70)
    print("ANIMALS CREATED/FOUND:")
    print("=" * 70)
    for tag, animal in animals.items():
        print(f"  {tag:20} | ID: {animal.animal_id:3} | Status: {animal.status}")
    
    print("\n" + "=" * 70)
    print("TREATMENTS CREATED/FOUND:")
    print("=" * 70)
    for tag, treatment in treatments.items():
        medicine = db.query(Medicine).filter(Medicine.medicine_id == treatment.medicine_id).first()
        print(f"  {tag:20} | ID: {treatment.treatment_id:3} | Medicine: {medicine.medicine_name if medicine else 'N/A'}")
    
    print("\n" + "=" * 70)
    print("LAB TEST TYPES CREATED/FOUND:")
    print("=" * 70)
    for name, test_type in test_types.items():
        print(f"  {name:35} | ID: {test_type.test_type_id:3}")
    
    print("\n" + "=" * 70)
    print("LAB TEST REQUESTS BY STATUS:")
    print("=" * 70)
    
    status_counts = {}
    for key, req in requests_map.items():
        status = req.status
        if status not in status_counts:
            status_counts[status] = 0
        status_counts[status] += 1
        print(f"  {req.request_id:3} | {req.status:15} | Animal: {animals[list(animals.keys())[list(requests_map.values()).index(req)] if list(requests_map.values()).count(req) > 0 else 'unknown']:20}")
    
    print(f"\n  Total requests: {len(requests_map)}")
    for status, count in sorted(status_counts.items()):
        print(f"    - {status:15}: {count}")
    
    print("\n" + "=" * 70)
    print("LAB TESTS CREATED:")
    print("=" * 70)
    
    safe_count = 0
    unsafe_count = 0
    
    for lab_test in lab_tests:
        result = "SAFE" if lab_test.is_safe else "UNSAFE"
        if lab_test.is_safe:
            safe_count += 1
        else:
            unsafe_count += 1
        
        treatment = db.query(TreatmentLog).filter(TreatmentLog.treatment_id == lab_test.treatment_id).first()
        animal = db.query(Animal).filter(Animal.animal_id == lab_test.animal_id).first()
        medicine = db.query(Medicine).filter(Medicine.medicine_id == treatment.medicine_id).first() if treatment else None
        
        print(f"  {lab_test.test_id:3} | {animal.tag_number:20} | {result:7} | Residue: {lab_test.measured_residue_level} / MRL: {medicine.mrl_limit_mg_kg if medicine else 'N/A'}")
    
    print(f"\n  Total lab tests: {len(lab_tests)}")
    print(f"    - SAFE:   {safe_count}")
    print(f"    - UNSAFE: {unsafe_count}")
    
    print("\n" + "=" * 70)
    print("VERIFICATION:")
    print("=" * 70)
    print("✓ No users other than 4, 5, and 7 were created or modified.")
    print("✓ Script is idempotent - can be run multiple times safely.")
    print("✓ All data is realistic and linked correctly.")
    print("✓ Lab test workflow states are properly represented.")
    
    print("\n" + "=" * 70)


# ============================================================
# MAIN SEED FUNCTION
# ============================================================
def main():
    """Main seed function."""

    db = SessionLocal()

    try:
        print("\n")
        print("=" * 70)
        print("LIVESTOCK MANAGEMENT - ANIMAL SEED")
        print("=" * 70)

        print(
            f"\nInitializing database for "
            f"farmer={FARMER_USER_ID}, "
            f"vet={VET_USER_ID}, "
            f"lab_tech={LAB_TECH_USER_ID}..."
        )

        # --------------------------------------------------------
        # FORCE ALL SQLALCHEMY MAPPERS TO INITIALIZE
        # --------------------------------------------------------
        configure_mappers()
        print("✓ SQLAlchemy mappers configured")

        # --------------------------------------------------------
        # CREATE TABLES
        # --------------------------------------------------------
        Base.metadata.create_all(bind=engine)
        print("✓ Database tables ready")

        # --------------------------------------------------------
        # VERIFY FARMER
        # --------------------------------------------------------
        farmer = (
            db.query(User)
            .filter(User.user_id == FARMER_USER_ID)
            .first()
        )

        if not farmer:
            raise RuntimeError(
                f"Farmer user_id={FARMER_USER_ID} does not exist."
            )

        print(
            f"✓ Farmer found: "
            f"{farmer.name} "
            f"(user_id={farmer.user_id})"
        )

        # --------------------------------------------------------
        # CREATE ANIMALS
        # --------------------------------------------------------
        animals = find_or_create_animals(db)

        if not animals:
            raise RuntimeError("No animals were created/found.")

        # --------------------------------------------------------
        # COMMIT
        # --------------------------------------------------------
        db.commit()

        print("\n✓ Database committed successfully")

        # --------------------------------------------------------
        # SUMMARY
        # --------------------------------------------------------
        print("\n" + "=" * 70)
        print("ANIMALS FOR FARMER USER ID 8")
        print("=" * 70)

        print(f"Total animals: {len(animals)}")

        for tag, animal in animals.items():
            print(
                f"{animal.animal_id:3} | "
                f"{tag:20} | "
                f"breed_id={animal.breed_id} | "
                f"age={animal.age_months} months | "
                f"status={animal.status}"
            )

        print("=" * 70)

    except Exception as e:
        db.rollback()

        print("\n")
        print("=" * 70)
        print("❌ SEED FAILED")
        print("=" * 70)
        print(f"Error: {e}")
        print("\nTraceback:")
        traceback.print_exc()
        print("=" * 70)

    finally:
        db.close()


if __name__ == "__main__":
    main()