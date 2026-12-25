
from backend.data_index import get_restaurant_menu


def filter_dishes_by_diet(dishes, diet):
    """
    Filter dishes according to the user's dietary preference.
    """

    diet = diet.lower()

    if diet == "veg":
        return [
            dish for dish in dishes
            if dish["veg_type"] == "veg"
        ]

    elif diet == "eggetarian":
        return [
            dish for dish in dishes
            if dish["veg_type"] in ["veg", "egg"]
        ]

    elif diet == "jain":
        return [
            dish for dish in dishes
            if dish["jain_friendly"] is True
        ]

    elif diet == "nonveg":
        return dishes

    else:
        return []


def filter_dishes_by_allergens(dishes, allergens):
    """
    Remove dishes containing the user's allergens.
    """

    allergens = {
        allergen.lower()
        for allergen in allergens
    }

    safe_dishes = []

    for dish in dishes:
        dish_allergens = {
            allergen.lower()
            for allergen in dish["allergens"]
        }

        if not dish_allergens.intersection(allergens):
            safe_dishes.append(dish)

    return safe_dishes


def filter_dishes_by_price(dishes, max_price):
    """
    Return dishes within the user's maximum dish price.
    """

    if max_price is None:
        return dishes

    return [
        dish for dish in dishes
        if dish["price"] <= max_price
    ]


def get_filtered_menu(
    restaurant_id,
    diet,
    allergens=None,
    max_price=None
):
    """
    Get a restaurant menu filtered by diet, allergens and price.
    """

    dishes = get_restaurant_menu(restaurant_id)

    filtered_dishes = filter_dishes_by_diet(
        dishes,
        diet
    )

    if allergens:
        filtered_dishes = filter_dishes_by_allergens(
            filtered_dishes,
            allergens
        )

    filtered_dishes = filter_dishes_by_price(
        filtered_dishes,
        max_price
    )

    return filtered_dishes
