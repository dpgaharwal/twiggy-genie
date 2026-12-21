from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import auth, cart, eval_token, orders, restaurants
from .db import Base, engine
from .seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_if_empty()
    yield


app = FastAPI(
    title="Twiggy Commerce API",
    description="Restaurants, menus, carts and orders behind Twiggy Genie.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(eval_token.router)
app.include_router(restaurants.router)
app.include_router(cart.router)
app.include_router(orders.router)


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "twiggy-commerce"}
