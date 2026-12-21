"""Token minting for the automated tests.

POST /api/eval/token creates a throwaway user with the profile the caller sends
and hands back a bearer token that works on the MCP endpoint too.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import CITY_CENTRES
from ..db import get_db
from ..models import User
from ..schemas import DIETS, EvalTokenRequest, TokenResponse
from ..security import create_token, hash_password

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.post("/token", response_model=TokenResponse)
def mint_token(body: EvalTokenRequest, db: Session = Depends(get_db)):
    city = body.city if body.city in CITY_CENTRES else "Bengaluru"
    lat, lng = CITY_CENTRES[city]
    diet = body.diet if body.diet in DIETS else "nonveg"
    suffix = uuid.uuid4().hex[:10]
    user = User(
        email=f"eval-{suffix}@twiggy.test",
        password_hash=hash_password(uuid.uuid4().hex),
        name="Eval user",
        city=city,
        address=body.address or f"{city} centre",
        lat=lat,
        lng=lng,
        diet=diet,
        allergens=[a.strip().lower() for a in body.allergens],
        budget=int(body.budget),
        is_eval_user=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(token=create_token(user), user_id=user.id)
