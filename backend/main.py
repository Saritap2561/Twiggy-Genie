
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel, Field

from backend.data_loader import restaurants
from backend.data_index import get_restaurant, get_restaurant_menu

from backend.menu_service import get_filtered_menu
from backend.restaurant_service import search_restaurants as find_restaurants

from backend.auth_service import (
    UserProfile,
    create_user,
    authenticate_user
)

from backend.cart_service import (
    add_to_cart,
    view_cart,
    remove_from_cart,
    clear_cart,
    get_user_cart
)

from backend.order_service import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
    advance_order_status
)

from backend.delivery_service import calculate_delivery_eta
from backend.mcp_server import mcp, mcp_app


# --------------------------------------------------
# APPLICATION
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie API",
    lifespan=lifespan
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class AddToCartRequest(BaseModel):
    restaurant_id: str
    dish_id: str
    quantity: int = 1


class RemoveFromCartRequest(BaseModel):
    dish_id: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirmed: bool
    high_value_confirmed: bool = False


class DeliveryETARequest(BaseModel):
    restaurant_id: str
    destination_lat: float
    destination_lng: float


class BudgetUpdateRequest(BaseModel):
    budget: float = Field(gt=0)


# --------------------------------------------------
# HELPER
# --------------------------------------------------

def extract_token(authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Valid bearer token required"
        )

    return authorization.split(" ", 1)[1].strip()


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

@app.post("/api/eval/token")
def generate_eval_token(profile: UserProfile):
    return create_user(profile)


@app.get("/api/me")
def get_current_user(
    current_user: UserProfile = Depends(authenticate_user)
):
    return {
        "message": "Authentication successful",
        "profile": current_user.model_dump()
    }


@app.put("/api/profile/budget")
def update_user_budget(
    request: BudgetUpdateRequest,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    cart = view_cart(token)

    if request.budget < cart["total_amount"]:
        raise HTTPException(
            status_code=400,
            detail="New budget cannot be lower than your current cart total"
        )

    current_user.budget = request.budget

    return {
        "message": "Budget updated successfully",
        "budget": current_user.budget
    }


# --------------------------------------------------
# BASIC ROUTES
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# --------------------------------------------------
# RESTAURANTS
# --------------------------------------------------

@app.get("/api/restaurants")
def list_restaurants():
    return {
        "total": len(restaurants),
        "restaurants": restaurants
    }


@app.get("/api/restaurants/search")
def search_restaurants(
    city: str = None,
    cuisine: str = None,
    is_open: bool = None,
    price_band: int = None
):
    results = find_restaurants(
        city=city,
        cuisine=cuisine,
        is_open=is_open,
        price_band=price_band
    )

    return {
        "total": len(results),
        "restaurants": results
    }


@app.get("/api/restaurants/{restaurant_id}")
def restaurant_details(restaurant_id: str):
    restaurant = get_restaurant(restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    return restaurant


@app.get("/api/restaurants/{restaurant_id}/menu")
def restaurant_menu(restaurant_id: str):
    restaurant = get_restaurant(restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = get_restaurant_menu(restaurant_id)

    return {
        "restaurant": restaurant["name"],
        "total_items": len(menu),
        "menu": menu
    }


@app.get("/api/restaurants/{restaurant_id}/filtered-menu")
def filtered_restaurant_menu(
    restaurant_id: str,
    diet: str = "veg",
    allergens: str = "",
    max_price: float = None
):
    restaurant = get_restaurant(restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    allowed_diets = [
        "veg",
        "jain",
        "eggetarian",
        "nonveg"
    ]

    if diet.lower() not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Invalid diet preference"
        )

    if max_price is not None and max_price < 0:
        raise HTTPException(
            status_code=400,
            detail="Maximum price cannot be negative"
        )

    allergen_list = [
        item.strip().lower()
        for item in allergens.split(",")
        if item.strip()
    ]

    menu = get_filtered_menu(
        restaurant_id=restaurant_id,
        diet=diet,
        allergens=allergen_list,
        max_price=max_price
    )

    return {
        "restaurant": restaurant["name"],
        "diet": diet,
        "allergens": allergen_list,
        "max_price": max_price,
        "total_items": len(menu),
        "menu": menu
    }


# --------------------------------------------------
# CART
# --------------------------------------------------

@app.get("/api/cart")
def get_cart(
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)
    return view_cart(token)


@app.post("/api/cart/add")
def add_cart_item(
    request: AddToCartRequest,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    if request.quantity < 1:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be at least 1"
        )

    restaurant = get_restaurant(request.restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if not restaurant["is_open"]:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    menu = get_filtered_menu(
        restaurant_id=request.restaurant_id,
        diet=current_user.diet,
        allergens=current_user.allergens
    )

    dish = next(
        (
            item for item in menu
            if item["id"] == request.dish_id
        ),
        None
    )

    if dish is None:
        raise HTTPException(
            status_code=400,
            detail="Dish does not match your dietary or allergen preferences"
        )

    cart = view_cart(token)

    if cart["cart"] and any(
        item["restaurant_id"] != request.restaurant_id
        for item in cart["cart"]
    ):
        raise HTTPException(
            status_code=400,
            detail="Please clear your cart before ordering from another restaurant"
        )

    new_total = (
        cart["total_amount"]
        + dish["price"] * request.quantity
    )

    if new_total > current_user.budget:
        raise HTTPException(
            status_code=400,
            detail="Adding this dish would exceed your budget"
        )

    return add_to_cart(
        user_token=token,
        restaurant_id=request.restaurant_id,
        dish_id=request.dish_id,
        quantity=request.quantity
    )


@app.delete("/api/cart/remove")
def remove_cart_item(
    request: RemoveFromCartRequest,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    result = remove_from_cart(
        user_token=token,
        dish_id=request.dish_id
    )

    if "error" in result:
        raise HTTPException(
            status_code=404,
            detail=result["error"]
        )

    return result


@app.delete("/api/cart/clear")
def clear_user_cart(
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)
    return clear_cart(token)


# --------------------------------------------------
# ORDERS
# --------------------------------------------------

@app.post("/api/orders/preview")
def create_order_preview(
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    result = preview_order(
        user_token=token,
        profile=current_user
    )

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result


@app.post("/api/orders/place")
def create_order(
    request: PlaceOrderRequest,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    result = place_order(
        user_token=token,
        confirmation_id=request.confirmation_id,
        confirmed=request.confirmed,
        high_value_confirmed=request.high_value_confirmed
    )

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result


@app.get("/api/orders/{order_id}")
def get_order(
    order_id: str,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    result = track_order(
        user_token=token,
        order_id=order_id
    )

    if "error" in result:
        raise HTTPException(
            status_code=404,
            detail=result["error"]
        )

    return result


@app.delete("/api/orders/{order_id}")
def delete_order(
    order_id: str,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    result = cancel_order(
        user_token=token,
        order_id=order_id
    )

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result


@app.patch("/api/orders/{order_id}/advance")
def advance_order(
    order_id: str,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    existing_order = track_order(token, order_id)

    if "error" in existing_order:
        raise HTTPException(
            status_code=404,
            detail=existing_order["error"]
        )

    result = advance_order_status(order_id)

    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )

    return result


# --------------------------------------------------
# DELIVERY ETA
# --------------------------------------------------

@app.post("/api/delivery/estimate")
def get_delivery_estimate(
    request: DeliveryETARequest,
    current_user: UserProfile = Depends(authenticate_user),
    authorization: str = Header(None)
):
    token = extract_token(authorization)

    restaurant = get_restaurant(request.restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    if not restaurant["is_open"]:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )

    menu = get_restaurant_menu(request.restaurant_id)

    if not menu:
        raise HTTPException(
            status_code=404,
            detail="Restaurant menu not found"
        )

    cart = get_user_cart(token)

    selected_items = [
        item for item in cart
        if item["restaurant_id"] == request.restaurant_id
    ]

    if selected_items:
        prep_times = []

        for cart_item in selected_items:
            dish = next(
                (
                    item for item in menu
                    if item["id"] == cart_item["dish_id"]
                ),
                None
            )

            if dish:
                prep_times.append(dish["prep_minutes"])

        prep_minutes = max(prep_times) if prep_times else max(
            dish["prep_minutes"] for dish in menu
        )

    else:
        prep_minutes = max(
            dish["prep_minutes"] for dish in menu
        )

    return calculate_delivery_eta(
        restaurant=restaurant,
        destination_lat=request.destination_lat,
        destination_lng=request.destination_lng,
        prep_minutes=prep_minutes
    )


# --------------------------------------------------
# MCP MOUNT
# --------------------------------------------------
# Keep this AFTER all FastAPI routes.
# The MCP app internally registers the /mcp route.

app.mount("/", mcp_app)
