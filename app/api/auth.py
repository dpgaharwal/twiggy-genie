from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..config import CITY_CENTRES
from ..db import get_db
from ..models import User
from ..schemas import LoginRequest, ProfileOut, SignupRequest, TokenResponse
from ..security import create_token, current_user, hash_password, verify_password

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/signup", response_model=TokenResponse, status_code=201)
def signup(body: SignupRequest, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "email already registered")
    lat, lng = CITY_CENTRES.get(body.city, CITY_CENTRES["Bengaluru"])
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        name=body.name,
        city=body.city,
        address=body.address,
        lat=lat,
        lng=lng,
        diet=body.diet,
        allergens=[a.strip().lower() for a in body.allergens],
        budget=body.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(token=create_token(user), user_id=user.id)


@router.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.strip().lower()).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong email or password")
    return TokenResponse(token=create_token(user), user_id=user.id)


@router.get("/me", response_model=ProfileOut)
def me(user: User = Depends(current_user)):
    return ProfileOut(
        id=user.id,
        email=user.email,
        name=user.name,
        city=user.city,
        address=user.address,
        diet=user.diet,
        allergens=list(user.allergens or []),
        budget=user.budget,
    )
