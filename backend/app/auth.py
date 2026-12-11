import os
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from dotenv import dotenv_values
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import ROOT, get_session
from app.models import User

router = APIRouter(prefix="/api/auth")
DB = Annotated[Session, Depends(get_session)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
hasher = PasswordHasher()
TTL = 1800


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Input):
    email: EmailStr
    password: SecretStr


class Registration(Login):
    name: Label
    password: Annotated[SecretStr, Field(min_length=12, max_length=1024)]


class Profile(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: str
    name: str
    role: str


class Token(BaseModel):
    user: Profile
    access_token: str
    expires_in: int = TTL
    token_type: str = "bearer"


def signing_key():
    key = os.environ.get("JWT_SECRET") or dotenv_values(ROOT / ".env").get("JWT_SECRET")
    if not key or len(key.encode()) < 32:
        raise RuntimeError("Configure a generated JWT signing key")
    return key


def unauthorized():
    return HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})


def current_user(db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None,
                                                Depends(HTTPBearer(auto_error=False))]):
    if credentials is None:
        raise unauthorized()
    try:
        claims = jwt.decode(credentials.credentials, signing_key(), algorithms=["HS256"],
                            options={"require": ["exp", "sub"]})
        uid = UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None
    user = db.get(User, uid)
    if user is None:
        raise unauthorized()
    return user


Member = Annotated[User, Depends(current_user)]


def administrator(user: Member):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user


Admin = Annotated[User, Depends(administrator)]


def commit_unique(db, detail):
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if error.orig.sqlstate == "23505":
            raise HTTPException(409, detail) from None
        raise


@router.post("/register", status_code=201, response_model=Profile)
def register(data: Registration, db: DB):
    user = User(name=data.name, email=data.email, password_hash=hasher.hash(data.password.get_secret_value()))
    db.add(user)
    commit_unique(db, "Email already registered")
    return user


@router.post("/login", response_model=Token)
def login(data: Login, db: DB):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None:
        raise unauthorized()
    try:
        hasher.verify(user.password_hash, data.password.get_secret_value())
    except VerificationError:
        raise unauthorized() from None
    expires = datetime.now(timezone.utc) + timedelta(seconds=TTL)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, signing_key(), algorithm="HS256")
    return Token(user=Profile.model_validate(user), access_token=token)
