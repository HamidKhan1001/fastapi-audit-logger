"""
Demo routes that simulate a real application.
The middleware intercepts writes automatically — no route changes needed.
"""
from typing import Any

from fastapi import APIRouter, Header, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["Demo"])

_db: dict[str, Any] = {}


class UserPayload(BaseModel):
    username: str
    email: str
    password: str
    role: str = "user"


class PaymentPayload(BaseModel):
    amount: float
    currency: str = "USD"
    credit_card: str
    cvv: str


@router.post("/users", status_code=201)
async def create_user(payload: UserPayload, request: Request, x_user_id: str = Header(default="anonymous")):
    request.state.user_id = x_user_id
    _db[payload.username] = payload.model_dump(exclude={"password"})
    return {"message": "User created", "username": payload.username}


@router.put("/users/{username}")
async def update_user(username: str, payload: dict, request: Request, x_user_id: str = Header(default="anonymous")):
    request.state.user_id = x_user_id
    _db[username] = {**_db.get(username, {}), **payload}
    return {"message": "User updated", "username": username}


@router.delete("/users/{username}", status_code=204)
async def delete_user(username: str, request: Request, x_user_id: str = Header(default="anonymous")):
    request.state.user_id = x_user_id
    _db.pop(username, None)


@router.post("/payments", status_code=201)
async def process_payment(payload: PaymentPayload, request: Request, x_user_id: str = Header(default="anonymous")):
    request.state.user_id = x_user_id
    return {"message": "Payment processed", "amount": payload.amount, "currency": payload.currency}


@router.get("/users/{username}")
async def get_user(username: str):
    return _db.get(username, {})
