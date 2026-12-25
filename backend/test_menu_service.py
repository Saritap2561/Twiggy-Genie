
from backend.menu_service import get_filtered_menu


print("===== COMBINED FILTER TEST =====")

menu = get_filtered_menu(
    restaurant_id="R003",
    diet="eggetarian",
    allergens=["dairy", "gluten"],
    max_price=300
)

print("Restaurant: R003")
print("Diet: Eggetarian")
print("Allergens: Dairy, Gluten")
print("Maximum price: Rs. 300")

print("\nTotal matching dishes:", len(menu))

for dish in menu:
    print(
        dish["name"],
        "| Type:", dish["veg_type"],
        "| Price: Rs.", dish["price"],
        "| Allergens:", dish["allergens"]
    )

print("\n===== COMBINED TEST COMPLETED =====")
