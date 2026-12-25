
# Store separate carts for each user
user_carts = {}


def get_user_cart(user_token):
    """
    Get the cart belonging to a specific user.
    """

    if user_token not in user_carts:
        user_carts[user_token] = []

    return user_carts[user_token]

from backend.data_index import get_restaurant, get_restaurant_menu


def add_to_cart(
    user_token,
    restaurant_id,
    dish_id,
    quantity=1
):
    """
    Add a dish to the user's cart.
    """

    restaurant = get_restaurant(restaurant_id)

    if restaurant is None:
        return {"error": "Restaurant not found"}

    menu = get_restaurant_menu(restaurant_id)

    dish = next(
        (item for item in menu if item["id"] == dish_id),
        None
    )

    if dish is None:
        return {"error": "Dish not found in this restaurant"}

    if quantity < 1:
        return {"error": "Quantity must be at least 1"}

    cart = get_user_cart(user_token)

    cart.append({
        "restaurant_id": restaurant_id,
        "restaurant_name": restaurant["name"],
        "dish_id": dish["id"],
        "name": dish["name"],
        "price": dish["price"],
        "quantity": quantity
    })

    return {
        "message": "Dish added to cart",
        "item": cart[-1],
        "total_items": len(cart)
    }

def view_cart(user_token):
    """
    Display the user's cart and calculate the total amount.
    """

    cart = get_user_cart(user_token)

    total_amount = 0

    for item in cart:
        total_amount += item["price"] * item["quantity"]

    return {
        "total_items": sum(
            item["quantity"] for item in cart
        ),
        "total_amount": total_amount,
        "cart": cart
    }

def remove_from_cart(user_token, dish_id):
    """
    Remove a dish from the user's cart.
    """

    cart = get_user_cart(user_token)

    for item in cart:
        if item["dish_id"] == dish_id:
            cart.remove(item)

            return {
                "message": "Dish removed from cart",
                "dish_id": dish_id
            }

    return {
        "error": "Dish not found in cart"
    }

def clear_cart(user_token):
    """
    Remove all items from the user's cart.
    """

    cart = get_user_cart(user_token)

    cart.clear()

    return {
        "message": "Cart cleared successfully",
        "total_items": 0,
        "total_amount": 0
    }
