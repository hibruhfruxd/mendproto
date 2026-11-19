from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import DEV_AUTH_BYPASS
from ..database import get_db
from ..models import User
from ..schemas import LogInRequest, SignUpRequest
from ..security import hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup")
def signup(payload: SignUpRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        email=email,
        full_name=payload.fullName.strip(),
        password_hash=hash_password(payload.password),
        ethics_policy_accepted=True,
    )
    db.add(user)
    db.commit()
    return {"user_id": user.user_id, "email": user.email, "full_name": user.full_name}


@router.post("/login")
def login(payload: LogInRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if DEV_AUTH_BYPASS:
        if not user:
            user = User(
                email=email,
                full_name=email.split("@")[0] or "Dev User",
                password_hash=hash_password(payload.password or "dev-password"),
                ethics_policy_accepted=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        return {"user_id": user.user_id, "email": user.email, "full_name": user.full_name, "dev_bypass": True}
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"user_id": user.user_id, "email": user.email, "full_name": user.full_name}
