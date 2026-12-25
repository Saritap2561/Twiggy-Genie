
from backend.cart_service import (
    add_to_cart,
    view_cart,
    remove_from_cart,
    clear_cart
)

user_token = "test_user_1"

# 1. Add two dishes
print("===== ADD TO CART =====")

add_to_cart(user_token, "R003", "D0055", 2)
add_to_cart(user_token, "R003", "D0056", 1)

print(view_cart(user_token))


# 2. Remove one dish
print("\n===== REMOVE FROM CART =====")

print(remove_from_cart(user_token, "D0055"))
print(view_cart(user_token))


# 3. Clear the remaining cart
print("\n===== CLEAR CART =====")

print(clear_cart(user_token))
print(view_cart(user_token))


# 4. Verify cart is empty
assert view_cart(user_token)["total_items"] == 0
assert view_cart(user_token)["total_amount"] == 0

print("\nCart operations test passed!")
