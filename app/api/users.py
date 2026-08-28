from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.api.animals import get_current_user
from datetime import timedelta

from app.db.session import get_db
from app.models.animals import Animal
from app.models.user import User, Role
from app.schemas.animals import AnimalResponse, AnimalsSummary, CategoryCount
from app.schemas.auth import UserCreate, LoginRequest
from app.schemas.auth import UserOut, TokenResponse, RoleOut
from app.utils.security import get_password_hash, verify_password, create_access_token
from app.models.password_reset import PasswordResetToken
import secrets
import hashlib
from datetime import datetime, timedelta
from app.schemas.auth import ForgotPasswordRequest, ResetPasswordRequest
from app.schemas.auth import MessageResponse

from app.services.email_service import send_password_reset_email
from fastapi import Request

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut)
def register(
    payload: UserCreate,
    db: Session = Depends(get_db)
):
    # Normalize role: use provided name or default to 'farmer'
    role_name = (payload.role_name or "farmer").strip()

    # Check existing user by email or phone
    existing = (
        db.query(User)
        .filter(
            (User.email == payload.email) |
            (User.phone_number == payload.phone_number)
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with given email or phone already exists"
        )

    # Get or create role (case-insensitive)
    role = (
        db.query(Role)
        .filter(func.lower(Role.role_name) == role_name.lower())
        .first()
    )

    if role is None:
        role = Role(role_name=role_name)
        db.add(role)
        db.flush()

    # Create user using resolved role
    try:
        hashed = get_password_hash(payload.password)
    except Exception:
        # If hashing fails, rollback any DB changes (e.g., created role) and return 500
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to hash password")

    user = User(
        name=payload.name,
        email=payload.email,
        hashed_password=hashed,
        phone_number=payload.phone_number,
        farm_name=payload.farm_name,
        role_id=role.role_id,
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)

    except Exception:
        import traceback
        tb = traceback.format_exc()
        print(tb)
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create user"
        )

    try:
        role_name_out = user.role.role_name if user.role else role.role_name
    except Exception:
        role_name_out = role.role_name

    return UserOut(
        user_id=user.user_id,
        name=user.name,
        email=user.email,
        phone_number=user.phone_number,
        role_name=role_name_out,
        farm_name=user.farm_name,
        created_at=user.created_at,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    access_token = create_access_token(subject=str(user.user_id), expires_delta=timedelta(minutes=60))

    return TokenResponse(access_token=access_token)



@router.get("/me", response_model=UserOut)
def get_current_authenticated_user(current_user: User = Depends(get_current_user)):
    try:
        role_name = current_user.role.role_name if current_user.role else ""
    except Exception:
        role_name = ""

    user_data = {
        "user_id": current_user.user_id,
        "name": current_user.name,
        "email": current_user.email,
        "phone_number": current_user.phone_number,
        "role_name": role_name,
        "farm_name": current_user.farm_name,
        "created_at": current_user.created_at,
    }

    return UserOut.model_validate(user_data)



@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()

    # Avoid user enumeration; always return a success-like message even if no account exists.
    if not user:
        return MessageResponse(message="If an account exists for this email, a password reset link has been sent.")

    # Revoke any existing unused tokens for this user
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.user_id,
        PasswordResetToken.used == False,
    ).update({"used": True})

    # Generate secure random token and store its hash
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires_at = datetime.utcnow() + timedelta(minutes=30)

    pr = PasswordResetToken(
        user_id=user.user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        used=False,
    )
    db.add(pr)
    db.commit()

    try:
        send_password_reset_email(user.email, token, expires_in_minutes=30)
    except RuntimeError:
        # Graceful fallback for local/dev environments where SMTP is not configured.
        # Do not leak the token in the response.
        return MessageResponse(message="If an account exists for this email, a password reset link has been sent.")

    return MessageResponse(message="A password reset link has been sent to your email.")


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()

    pr = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.used == False,
        PasswordResetToken.expires_at > datetime.utcnow(),
    ).first()

    if not pr:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")

    user = db.query(User).filter(User.user_id == pr.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Mark token used and update password
    pr.used = True
    try:
        user.hashed_password = get_password_hash(payload.new_password)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to hash new password")

    db.add(pr)
    db.add(user)
    db.commit()

    return MessageResponse(message="Password has been reset successfully")


@router.get("/roles", response_model=list[RoleOut])
def get_roles(db: Session = Depends(get_db)):
    roles = db.query(Role).all()
    return [RoleOut(role_id=r.role_id, role_name=r.role_name) for r in roles]

@router.get("/get-all-users", response_model=list[UserOut])
def get_all_users(db: Session = Depends(get_db)):
    users = db.query(User).all()

    result = []
    for u in users:
        role_name = None
        try:
            role_name = u.role.role_name if u.role else None
        except Exception:
            role_name = None

        result.append(
            UserOut(
                user_id=u.user_id,
                name=u.name,
                email=u.email,
                phone_number=u.phone_number,
                role_name=role_name or "",
                farm_name=u.farm_name,
                created_at=u.created_at,
            )
        )

    return result


@router.get("/veterinarians", response_model=list[UserOut])
def get_veterinarians(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    vets = (
        db.query(User)
        .join(Role, User.role_id == Role.role_id)
        .filter(func.lower(Role.role_name) == "veterinarian")
        .all()
    )

    result = []
    for u in vets:
        result.append(
            UserOut(
                user_id=u.user_id,
                name=u.name,
                email=u.email,
                phone_number=u.phone_number,
                role_name="veterinarian",
                farm_name=u.farm_name,
                created_at=u.created_at,
            )
        )
    return result


@router.post("/debug-raw")
async def debug_raw(request: Request):
    """Temporary debug endpoint: returns the raw request body as text."""
    raw = await request.body()
    try:
        text = raw.decode('utf-8')
    except Exception:
        text = str(raw)
    return {"raw": text}


@router.put("/user/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Only allow owner or admin
    target = db.query(User).filter(User.user_id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if current_user.user_id != user_id:
        try:
            role_name = current_user.role.role_name.lower() if current_user.role else ""
        except Exception:
            role_name = ""
        if role_name != "admin":
            raise HTTPException(status_code=403, detail="Forbidden")

    # Normalize role
    role_name = payload.role_name.strip().lower()

    # Get or create role
    role = (
        db.query(Role)
        .filter(func.lower(Role.role_name) == role_name)
        .first()
    )
    if role is None:
        role = Role(role_name=role_name)
        db.add(role)
        db.flush()

    # Ensure email/phone uniqueness if changed
    if payload.email and payload.email != target.email:
        exists = db.query(User).filter(User.email == payload.email).first()
        if exists:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use")
        target.email = payload.email

    if payload.phone_number and payload.phone_number != target.phone_number:
        exists = db.query(User).filter(User.phone_number == payload.phone_number).first()
        if exists:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phone number already in use")
        target.phone_number = payload.phone_number

    # Update fields
    target.name = payload.name
    target.farm_name = payload.farm_name
    target.role_id = role.role_id

    # Update password if provided
    if getattr(payload, 'password', None):
        try:
            target.hashed_password = get_password_hash(payload.password)
        except Exception:
            db.rollback()
            raise HTTPException(status_code=500, detail="Failed to hash password")

    db.add(target)
    db.commit()
    db.refresh(target)

    try:
        role_name_out = target.role.role_name if target.role else ""
    except Exception:
        role_name_out = ""

    return UserOut(
        user_id=target.user_id,
        name=target.name,
        email=target.email,
        phone_number=target.phone_number,
        role_name=role_name_out,
        farm_name=target.farm_name,
        created_at=target.created_at,
    )


@router.delete("/user/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    target = db.query(User).filter(User.user_id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    # Only admin can delete others; owner can delete self
    if current_user.user_id != user_id:
        try:
            role_name = current_user.role.role_name.lower() if current_user.role else ""
        except Exception:
            role_name = ""
        if role_name != "admin":
            raise HTTPException(status_code=403, detail="Forbidden")

    db.delete(target)
    db.commit()

    return MessageResponse(message="User deleted successfully")


@router.get("/user/{user_id}", response_model=AnimalsSummary)
def get_user_summary(user_id: int, include_tags: bool = False, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Ensure target user exists
    target = db.query(User).filter(User.user_id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    # Permission: owner or admin
    if current_user.user_id != user_id:
        try:
            role_name = current_user.role.role_name.lower() if current_user.role else ""
        except Exception:
            role_name = ""
        if role_name != "admin":
            raise HTTPException(status_code=403, detail="Forbidden")

    animals = db.query(Animal).filter(Animal.user_id == user_id).all()

    summary: dict[str, dict] = {}
    for a in animals:
        cat = None
        try:
            cat = a.breed.animal_category if a.breed and a.breed.animal_category else "unknown"
        except Exception:
            cat = "unknown"

        if cat not in summary:
            summary[cat] = {"count": 0, "tags": []}
        summary[cat]["count"] += 1
        if include_tags:
            summary[cat]["tags"].append(a.tag_number)

    category_counts: list[CategoryCount] = []
    for cat, info in summary.items():
        category_counts.append(CategoryCount(animal_category=cat, count=info["count"], tag_numbers=(info["tags"] if include_tags else None)))

    # Convert ORM objects to Pydantic models (pydantic v2) using model_validate
    animals_out = [AnimalResponse.model_validate(a) for a in animals]

    # Build a plain dict for the user to ensure required fields (like role_name) are present
    try:
        role_name = target.role.role_name if target.role and getattr(target.role, 'role_name', None) else ""
    except Exception:
        role_name = ""

    user_data = {
        "user_id": target.user_id,
        "name": target.name,
        "email": target.email,
        "phone_number": target.phone_number,
        "role_name": role_name,
        "farm_name": target.farm_name,
        "created_at": target.created_at,
    }

    user_out = UserOut.model_validate(user_data)

    payload = AnimalsSummary(
        count=len(animals),
        animals=animals_out,
        category_counts=(category_counts if category_counts else None),
        user=user_out,
    )

    return payload