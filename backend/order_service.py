
from datetime import datetime, timedelta, timezone
import secrets
import copy

from backend.cart_service import get_user_cart, clear_cart
from backend.data_index import get_restaurant, get_restaurant_menu


# Temporary in-memory storage
pending_confirmations = {}
orders = {}

# Order lifecycle
ORDER_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
]


def validate_cart(user_token, profile):
    """Validate cart items against user preferences and budget."""

    cart = get_user_cart(user_token)

    if not cart:
        return None, "Your cart is empty"

    restaurant_ids = {
        item["restaurant_id"] for item in cart
    }

    if len(restaurant_ids) != 1:
        return None, "Please order from one restaurant at a time"

    restaurant_id = next(iter(restaurant_ids))
    restaurant = get_restaurant(restaurant_id)

    if restaurant is None:
        return None, "Restaurant not found"

    if not restaurant["is_open"]:
        return None, "Restaurant is currently closed"

    total_amount = sum(
        item["price"] * item["quantity"]
        for item in cart
    )

    if total_amount > profile.budget:
        return None, (
            f"Cart total ₹{total_amount} exceeds "
            f"your budget of ₹{profile.budget}"
        )

    menu = get_restaurant_menu(restaurant_id)

    for cart_item in cart:

        dish = next(
            (
                item for item in menu
                if item["id"] == cart_item["dish_id"]
            ),
            None
        )

        if dish is None:
            return None, "Dish no longer exists in the menu"

        diet = profile.diet.lower()

        if diet == "veg" and dish["veg_type"] != "veg":
            return None, "Your cart contains a non-vegetarian dish"

        if diet == "eggetarian" and dish["veg_type"] not in ["veg", "egg"]:
            return None, "Your cart contains an unsuitable dish"

        if diet == "jain" and dish["jain_friendly"] is not True:
            return None, "Your cart contains a non-Jain-friendly dish"

        dish_allergens = {
            item.lower() for item in dish["allergens"]
        }

        user_allergens = {
            item.lower() for item in profile.allergens
        }

        if dish_allergens.intersection(user_allergens):
            return None, "Your cart contains an allergen-sensitive dish"

    return {
        "restaurant": restaurant,
        "cart": copy.deepcopy(cart),
        "total_items": sum(item["quantity"] for item in cart),
        "total_amount": total_amount
    }, None


def preview_order(user_token, profile):
    """Preview the order and generate a temporary confirmation ID."""

    result, error = validate_cart(user_token, profile)

    if error:
        return {"error": error}

    confirmation_id = secrets.token_urlsafe(24)

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

    pending_confirmations[confirmation_id] = {
        "user_token": user_token,
        "order_data": result,
        "expires_at": expires_at
    }

    return {
        "message": "Order preview created. Please confirm before placing.",
        "confirmation_id": confirmation_id,
        "expires_at": expires_at.isoformat(),
        "restaurant": result["restaurant"]["name"],
        "items": result["cart"],
        "total_items": result["total_items"],
        "total_amount": result["total_amount"],
        "high_value_confirmation_required": result["total_amount"] > 2000,
        "requires_confirmation": True
    }


def place_order(
    user_token,
    confirmation_id,
    confirmed,
    high_value_confirmed=False
):
    """Place an order only after all required confirmations."""

    if confirmed is not True:
        return {
            "error": "Explicit order confirmation is required"
        }

    confirmation = pending_confirmations.get(confirmation_id)

    if confirmation is None:
        return {
            "error": "Invalid or expired confirmation ID"
        }

    if confirmation["user_token"] != user_token:
        return {
            "error": "This confirmation belongs to another user"
        }

    if datetime.now(timezone.utc) > confirmation["expires_at"]:
        del pending_confirmations[confirmation_id]
        return {
            "error": "Confirmation ID has expired. Preview again"
        }

    total_amount = confirmation["order_data"]["total_amount"]

    # Additional confirmation for orders above ₹2,000
    if total_amount > 2000 and high_value_confirmed is not True:
        return {
            "error": "Order exceeds ₹2,000. Additional confirmation is required.",
            "high_value_confirmation_required": True,
            "total_amount": total_amount
        }

    # Revalidate the cart before placing the order
    profile = get_profile(user_token)

    if profile is None:
        return {"error": "User authentication expired"}

    order_data, error = validate_cart(user_token, profile)

    if error:
        return {"error": error}

    # Make sure the cart has not changed since preview
    if order_data["cart"] != confirmation["order_data"]["cart"]:
        return {
            "error": "Cart changed. Please preview the order again"
        }

    order_id = "TWG-" + secrets.token_hex(4).upper()

    order = {
        "order_id": order_id,
        "user_token": user_token,
        "restaurant": order_data["restaurant"]["name"],
        "restaurant_id": order_data["restaurant"]["id"],
        "items": order_data["cart"],
        "total_items": order_data["total_items"],
        "total_amount": order_data["total_amount"],
        "status": "PLACED",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status_history": ["PLACED"]
    }

    orders[order_id] = order

    clear_cart(user_token)
    del pending_confirmations[confirmation_id]

    return {
        "message": "Order placed successfully",
        "order": copy.deepcopy(order)
    }


def get_profile(user_token):
    """Retrieve the profile associated with the token."""

    from backend.auth_service import get_user_from_token

    return get_user_from_token(user_token)


def track_order(user_token, order_id):
    """Track an order belonging to the authenticated user."""

    order = orders.get(order_id)

    if order is None:
        return {"error": "Order not found"}

    if order["user_token"] != user_token:
        return {
            "error": "You are not authorized to track this order"
        }

    return copy.deepcopy(order)


def cancel_order(user_token, order_id):
    """Cancel an order before it goes out for delivery."""

    order = orders.get(order_id)

    if order is None:
        return {"error": "Order not found"}

    if order["user_token"] != user_token:
        return {
            "error": "You are not authorized to cancel this order"
        }

    if order["status"] in ["OUT_FOR_DELIVERY", "DELIVERED"]:
        return {
            "error": "This order can no longer be cancelled"
        }

    if order["status"] == "CANCELLED":
        return {"error": "Order is already cancelled"}

    order["status"] = "CANCELLED"
    order["status_history"].append("CANCELLED")

    return {
        "message": "Order cancelled successfully",
        "order_id": order_id,
        "status": "CANCELLED"
    }


def advance_order_status(order_id):
    """Simulate the next stage of an order lifecycle."""

    order = orders.get(order_id)

    if order is None:
        return {"error": "Order not found"}

    if order["status"] in ["DELIVERED", "CANCELLED"]:
        return {
            "error": "Order has already reached a final status"
        }

    current_index = ORDER_STATUSES.index(order["status"])
    next_status = ORDER_STATUSES[current_index + 1]

    order["status"] = next_status
    order["status_history"].append(next_status)

    return {
        "order_id": order_id,
        "status": next_status,
        "status_history": order["status_history"]
    }
