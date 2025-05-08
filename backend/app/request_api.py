import json

import requests
from fastapi import HTTPException


def get_road_data(start: str, end: str):

    res = requests.get(f"https://maps.googleapis.com/maps/api/directions/json?origin={start}&destination={end}&mode=driving&traffic_model=optimistic&departure_time=now&language=ar&key=AIzaSyDhRyTiDMtcWxQ9iFjhWWyevktMdi6NOOs")
    if res.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to get road data")
    json_data = json.loads(res.text)['routes']
    return json_data
