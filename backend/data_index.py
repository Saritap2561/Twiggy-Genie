
from backend.data_loader import restaurants, dishes


# Create a quick lookup for restaurants using their IDs
restaurant_by_id = {
    restaurant["id"]: restaurant
    for restaurant in restaurants
}


# Group dishes by their restaurant IDs
dishes_by_restaurant = {}

for dish in dishes:
    restaurant_id = dish["restaurant_id"]

    if restaurant_id not in dishes_by_restaurant:
        dishes_by_restaurant[restaurant_id] = []

    dishes_by_restaurant[restaurant_id].append(dish)


def get_restaurant(restaurant_id):
    return restaurant_by_id.get(restaurant_id)


def get_restaurant_menu(restaurant_id):
    return dishes_by_restaurant.get(restaurant_id, [])


if __name__ == "__main__":
    print("===== DATA INDEX TEST =====")

    first_restaurant = restaurants[0]
    restaurant_id = first_restaurant["id"]

    print("Restaurant:", get_restaurant(restaurant_id)["name"])
    print("Menu items:", len(get_restaurant_menu(restaurant_id)))

    print("\n===== INDEX TEST COMPLETED =====")
