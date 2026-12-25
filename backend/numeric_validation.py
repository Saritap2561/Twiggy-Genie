
from backend.data_loader import restaurants, dishes


def check_dish_prices():
    invalid = [
        dish for dish in dishes
        if not isinstance(dish.get("price"), (int, float))
        or dish["price"] <= 0
    ]

    print("Invalid dish prices:", len(invalid))


def check_ratings():
    invalid_dishes = [
        dish for dish in dishes
        if not isinstance(dish.get("rating"), (int, float))
        or not 0 <= dish["rating"] <= 5
    ]

    invalid_restaurants = [
        restaurant for restaurant in restaurants
        if not isinstance(restaurant.get("rating"), (int, float))
        or not 0 <= restaurant["rating"] <= 5
    ]

    print("Invalid dish ratings:", len(invalid_dishes))
    print("Invalid restaurant ratings:", len(invalid_restaurants))


def check_prep_time():
    invalid = [
        dish for dish in dishes
        if not isinstance(dish.get("prep_minutes"), (int, float))
        or dish["prep_minutes"] <= 0
    ]

    print("Invalid preparation times:", len(invalid))


def check_coordinates():
    invalid = [
        restaurant for restaurant in restaurants
        if not isinstance(restaurant.get("lat"), (int, float))
        or not isinstance(restaurant.get("lng"), (int, float))
        or not -90 <= restaurant["lat"] <= 90
        or not -180 <= restaurant["lng"] <= 180
    ]

    print("Invalid restaurant coordinates:", len(invalid))


if __name__ == "__main__":
    print("===== NUMERIC DATA VALIDATION =====")

    check_dish_prices()
    check_ratings()
    check_prep_time()
    check_coordinates()

    print("\n===== VALIDATION COMPLETED =====")
