
from fastapi import HTTPException

from backend.auth_service import (
    UserProfile,
    create_user,
    get_user_from_token,
    authenticate_user
)


print("===== AUTHENTICATION TEST =====")

# Create a user
profile = UserProfile(
    diet="veg",
    allergens=["peanut"],
    city="Bengaluru",
    budget=500
)

user = create_user(profile)
token = user["access_token"]

print("\nUser created successfully!")

# Test valid token
print("\nTesting valid token:")

authenticated_user = authenticate_user(
    authorization=f"Bearer {token}"
)

if authenticated_user == profile:
    print("Valid token accepted successfully!")

# Test missing token
print("\nTesting missing token:")

try:
    authenticate_user(authorization=None)
except HTTPException as error:
    print("Missing token rejected:", error.status_code)

# Test invalid token
print("\nTesting invalid token:")

try:
    authenticate_user(
        authorization="Bearer invalid_token"
    )
except HTTPException as error:
    print("Invalid token rejected:", error.status_code)

# Test incorrect format
print("\nTesting incorrect authorization format:")

try:
    authenticate_user(authorization="Token abc123")
except HTTPException as error:
    print("Incorrect format rejected:", error.status_code)

print("\n===== AUTHENTICATION TEST COMPLETED =====")
