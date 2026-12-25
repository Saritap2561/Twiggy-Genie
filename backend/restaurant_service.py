
from backend.data_loader import restaurants


def search_restaurants(
    city=None,
    cuisine=None,
    is_open=None,
    price_band=None
):
    """
    Search restaurants using city, cuisine,
    availability and price band.
    """

    results = restaurants

    # Filter by city
    if city:
        results = [
            restaurant for restaurant in results
            if city.lower() in restaurant["city"].lower()
        ]

    # Filter by cuisine
    if cuisine:
        results = [
            restaurant for restaurant in results
            if cuisine.lower() in restaurant["cuisine"].lower()
        ]

    # Filter by open or closed status
    if is_open is not None:
        results = [
            restaurant for restaurant in results
            if restaurant["is_open"] == is_open
        ]

    # Filter by price band
    if price_band is not None:
        results = [
            restaurant for restaurant in results
            if restaurant["price_band"] == price_band
        ]

    return results
