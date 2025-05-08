import json

import requests


def get_road_data(start: str, end: str):

    res = requests.get(f"https://maps.googleapis.com/maps/api/directions/json?origin={start}&destination={end}&mode=driving&traffic_model=optimistic&departure_time=now&language=ar&key=AIzaSyDhRyTiDMtcWxQ9iFjhWWyevktMdi6NOOs")
    json_data = json.loads(res.text)['routes']
    return json_data
