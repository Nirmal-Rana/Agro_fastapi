from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import AuthOut, LoginIn, SignupIn
from app.security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _token_response(user: User, code: int = 200) -> JSONResponse:
    token = create_token(user.id)
    res = JSONResponse(
        status_code=code,
        content={"access_token": token, "token_type": "bearer", "name": user.name},
    )
    res.set_cookie(
        "agro_session",
        token,
        httponly=True,
        samesite="lax",
        path="/",
        max_age=86400,
    )
    return res


@router.post("/signup", response_model=AuthOut, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupIn, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    phone = payload.phone.strip() if getattr(payload, "phone", None) else None
    farm_location = (
        payload.farm_location.strip()
        if getattr(payload, "farm_location", None)
        else None
    )

    user = User(
        name=payload.name.strip(),
        email=email,
        phone=phone or None,
        farm_location=farm_location or None,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_response(user, status.HTTP_201_CREATED)


@router.post("/login", response_model=AuthOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return _token_response(user)


@router.post("/logout")
def logout():
    res = JSONResponse(content={"ok": True})
    res.delete_cookie("agro_session", path="/")
    return res
