
import math


def calculate_distance(
    restaurant_lat,
    restaurant_lng,
    destination_lat,
    destination_lng
):
    """
    Calculate straight-line distance using the Haversine formula.
    """

    earth_radius_km = 6371

    lat1 = math.radians(restaurant_lat)
    lat2 = math.radians(destination_lat)

    lat_difference = math.radians(
        destination_lat - restaurant_lat
    )

    lng_difference = math.radians(
        destination_lng - restaurant_lng
    )

    a = (
        math.sin(lat_difference / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(lng_difference / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius_km * c


def calculate_delivery_eta(
    restaurant,
    destination_lat,
    destination_lng,
    prep_minutes
):
    """
    Estimate delivery distance and preparation + travel time.

    Road distance is approximated using a road multiplier.
    This is not live traffic or navigation data.
    """

    straight_distance = calculate_distance(
        restaurant["lat"],
        restaurant["lng"],
        destination_lat,
        destination_lng
    )

    # Approximate road distance
    road_distance = straight_distance * 1.3

    # Assumed average delivery speed: 25 km/hour
    average_speed = 25

    travel_minutes = (road_distance / average_speed) * 60

    total_eta = prep_minutes + travel_minutes

    return {
        "restaurant": restaurant["name"],
        "straight_distance_km": round(straight_distance, 2),
        "estimated_road_distance_km": round(road_distance, 2),
        "preparation_minutes": prep_minutes,
        "estimated_travel_minutes": round(travel_minutes),
        "estimated_total_minutes": round(total_eta),
        "note": "Estimated ETA; actual traffic and route may vary."
    }
