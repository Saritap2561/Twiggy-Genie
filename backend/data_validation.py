
from backend.data_loader import dishes


def check_diet_categories():
    print("\nChecking diet categories:")

    allowed_categories = {"veg", "egg", "nonveg"}

    invalid = [
        dish for dish in dishes
        if dish.get("veg_type") not in allowed_categories
    ]

    print("Invalid diet categories:", len(invalid))


def check_jain_values():
    print("\nChecking Jain-friendly values:")

    invalid = [
        dish for dish in dishes
        if not isinstance(dish.get("jain_friendly"), bool)
    ]

    print("Invalid Jain values:", len(invalid))


def check_allergen_values():
    print("\nChecking allergen fields:")

    invalid = [
        dish for dish in dishes
        if not isinstance(dish.get("allergens"), list)
    ]

    print("Invalid allergen fields:", len(invalid))


def run_validation():
    print("===== DIET AND ALLERGEN VALIDATION =====")

    check_diet_categories()
    check_jain_values()
    check_allergen_values()

    print("\n===== VALIDATION COMPLETED =====")


if __name__ == "__main__":
    run_validation()
