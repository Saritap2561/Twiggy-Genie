
from contextvars import ContextVar

from mcp.server.fastmcp import FastMCP

from backend.auth_service import get_user_from_token
from backend.restaurant_service import (
    search_restaurants as find_restaurants
)
from backend.data_index import get_restaurant
from backend.menu_service import get_filtered_menu

from backend.cart_service import (
    add_to_cart as cart_add,
    view_cart as cart_view
)

from backend.order_service import (
    preview_order as order_preview,
    place_order as order_place,
    track_order as order_track,
    cancel_order as order_cancel
)


# Authenticated user token for each request
current_token = ContextVar("current_token", default=None)

mcp = FastMCP("Twiggy Genie")


def get_authenticated_user():
    token = current_token.get()

    if not token:
        raise ValueError("Authentication required")

    profile = get_user_from_token(token)

    if profile is None:
        raise ValueError("Invalid or expired token")

    return token, profile


@mcp.tool()
def search_restaurants(city: str = "", cuisine: str = ""):
    """Search restaurants in the user's city."""

    token, profile = get_authenticated_user()

    results = find_restaurants(
        city=city or profile.city,
        cuisine=cuisine or None
    )

    return {
        "total": len(results),
        "restaurants": results
    }


@mcp.tool()
def get_menu(restaurant_id: str):
    """Get menu filtered by diet and allergens."""

    token, profile = get_authenticated_user()

    restaurant = get_restaurant(restaurant_id)

    if restaurant is None:
        return {"error": "Restaurant not found"}

    menu = get_filtered_menu(
        restaurant_id=restaurant_id,
        diet=profile.diet,
        allergens=profile.allergens
    )

    return {
        "restaurant": restaurant["name"],
        "total_items": len(menu),
        "menu": menu
    }


@mcp.tool()
def add_to_cart(
    restaurant_id: str,
    dish_id: str,
    quantity: int = 1
):
    """Add a safe dish to the user's cart."""

    token, profile = get_authenticated_user()

    if quantity < 1:
        return {"error": "Quantity must be at least 1"}

    restaurant = get_restaurant(restaurant_id)

    if restaurant is None:
        return {"error": "Restaurant not found"}

    if not restaurant["is_open"]:
        return {"error": "Restaurant is currently closed"}

    menu = get_filtered_menu(
        restaurant_id=restaurant_id,
        diet=profile.diet,
        allergens=profile.allergens
    )

    dish = next(
        (item for item in menu if item["id"] == dish_id),
        None
    )

    if dish is None:
        return {
            "error": "Dish does not match dietary or allergen preferences"
        }

    cart = cart_view(token)

    if cart["cart"] and any(
        item["restaurant_id"] != restaurant_id
        for item in cart["cart"]
    ):
        return {
            "error": "Please clear your cart before choosing another restaurant"
        }

    new_total = cart["total_amount"] + dish["price"] * quantity

    if new_total > profile.budget:
        return {"error": "Adding this dish would exceed your budget"}

    return cart_add(
        user_token=token,
        restaurant_id=restaurant_id,
        dish_id=dish_id,
        quantity=quantity
    )


@mcp.tool()
def view_cart():
    """View the authenticated user's cart."""

    token, profile = get_authenticated_user()
    return cart_view(token)


@mcp.tool()
def preview_order():
    """Preview the cart and create an order confirmation ID."""

    token, profile = get_authenticated_user()
    return order_preview(token, profile)


@mcp.tool()
def place_order(
    confirmation_id: str,
    confirmed: bool,
    high_value_confirmed: bool = False
):
    """Place an order only after explicit confirmation."""
    token, profile = get_authenticated_user()

    return order_place(
        user_token=token,
        confirmation_id=confirmation_id,
        confirmed=confirmed,
        high_value_confirmed=high_value_confirmed
    )
@mcp.tool()
def track_order(order_id: str):
    """Track an order belonging to the authenticated user."""

    token, profile = get_authenticated_user()
    return order_track(token, order_id)


@mcp.tool()
def cancel_order(order_id: str):
    """Cancel an eligible order belonging to the authenticated user."""

    token, profile = get_authenticated_user()
    return order_cancel(token, order_id)


class AuthenticatedMCPApp:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization", b""
        ).decode()

        if not authorization.startswith("Bearer "):
            await self.send_unauthorized(send)
            return

        token = authorization.split(" ", 1)[1].strip()

        if get_user_from_token(token) is None:
            await self.send_unauthorized(send)
            return

        context_token = current_token.set(token)

        try:
            await self.app(scope, receive, send)
        finally:
            current_token.reset(context_token)

    async def send_unauthorized(self, send):

        body = b'{"detail":"Invalid or missing bearer token"}'

        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode())
            ]
        })

        await send({
            "type": "http.response.body",
            "body": body
        })


mcp_app = AuthenticatedMCPApp(
    mcp.streamable_http_app()
)
