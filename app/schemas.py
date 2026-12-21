from pydantic import BaseModel, Field

DIETS = ("veg", "jain", "eggetarian", "nonveg")


class SignupRequest(BaseModel):
    email: str
    password: str = Field(min_length=6, max_length=128)
    name: str = ""
    city: str = "Bengaluru"
    address: str = ""
    diet: str = "nonveg"
    allergens: list[str] = []
    budget: int = 500


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    token: str
    user_id: str


class ProfileOut(BaseModel):
    id: str
    email: str
    name: str
    city: str
    address: str
    diet: str
    allergens: list[str]
    budget: int


class EvalTokenRequest(BaseModel):
    diet: str = "nonveg"
    allergens: list[str] = []
    city: str = "Bengaluru"
    budget: int = 500
    address: str = ""


class AddItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


class UpdateItemRequest(BaseModel):
    quantity: int = Field(ge=0, le=20)


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False
