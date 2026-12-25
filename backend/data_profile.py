
from backend.data_loader import restaurants, dishes


def show_categories(data, field, name):
    values = sorted({
        str(item[field])
        for item in data
        if field in item and item[field] is not None
    })

    print(f"\n{name}:")
    print(values)


def show_numeric_range(data, field, name):
    values = [
        item[field]
        for item in data
        if isinstance(item.get(field), (int, float))
    ]

    if values:
        print(
            f"\n{name}: Minimum = {min(values)}, "
            f"Maximum = {max(values)}"
        )


print("===== DATASET PROFILE =====")

show_categories(dishes, "veg_type", "Diet categories")
show_categories(dishes, "spice_level", "Spice levels")
show_categories(dishes, "allergens", "Allergen values")

show_numeric_range(dishes, "price", "Dish prices")
show_numeric_range(dishes, "rating", "Dish ratings")
show_numeric_range(dishes, "prep_minutes", "Preparation time")

show_numeric_range(restaurants, "rating", "Restaurant ratings")

print("\n===== PROFILE COMPLETED =====")
