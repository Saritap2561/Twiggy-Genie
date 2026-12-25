
from pydantic import BaseModel, Field
from typing import Literal
from fastapi import Header, HTTPException


class UserProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]

    allergens: list[str] = Field(default_factory=list)

    city: str

    budget: float = Field(gt=0)


import secrets


# Temporary storage for user profiles and tokens
users = {}


def create_user(profile: UserProfile):
    """
    Create a new user and generate a unique access token.
    """

    token = secrets.token_urlsafe(32)

    users[token] = profile

    return {
        "access_token": token,
        "token_type": "bearer",
        "profile": profile.model_dump()
    }


def get_user_from_token(token: str):
    """
    Find a user using their authentication token.
    """

    return users.get(token)

def authenticate_user(authorization: str = Header(None)):
    """
    Verify the user's bearer token.
    """

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authorization token is required"
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization format"
        )

    token = authorization.split(" ", 1)[1]

    user = get_user_from_token(token)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    return user
