
import json
from pathlib import Path

DATA_FOLDER = (
    Path(__file__).parent.parent
    / "data"
    / "dataset"
    / "twiggy_genie_v1"
)


def load_json(filename):
    file_path = DATA_FOLDER / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


restaurants = load_json("restaurants.json")
dishes = load_json("dishes.json")


def get_restaurants():
    return restaurants


def get_dishes():
    return dishes
