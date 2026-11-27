
import json
import urllib.parse
import urllib.request
import time

DATA_SOURCE = "OpenStreetMap - Overpass API"

# مركز منطقة الاختبار: حي الروضة، الرياض
SEARCH_LATITUDE = 24.73472
SEARCH_LONGITUDE = 46.76778
SEARCH_RADIUS_KM = 5


def get_competitors():

    radius_meters = SEARCH_RADIUS_KM * 1000

    query = f"""
    [out:json][timeout:40];
    (
      node["amenity"~"^(restaurant|fast_food|cafe)$"]
      (around:{radius_meters},{SEARCH_LATITUDE},{SEARCH_LONGITUDE});

      way["amenity"~"^(restaurant|fast_food|cafe)$"]
      (around:{radius_meters},{SEARCH_LATITUDE},{SEARCH_LONGITUDE});

      relation["amenity"~"^(restaurant|fast_food|cafe)$"]
      (around:{radius_meters},{SEARCH_LATITUDE},{SEARCH_LONGITUDE});
    );
    out center tags;
    """

    url = "https://overpass-api.de/api/interpreter"

    data = urllib.parse.urlencode({
        "data": query
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": "Shefzar-AI-Marketing/1.0"
        },
        method="POST"
    )

    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                result = json.loads(response.read().decode("utf-8"))
            break

        except Exception as exc:
            if attempt == 2:
                raise RuntimeError(
                    f"OpenStreetMap data retrieval failed after 3 attempts: {exc}"
                )

            time.sleep(5)

    competitors = []
    seen = set()

    category_names = {
        "restaurant": "مطعم",
        "fast_food": "وجبات سريعة",
        "cafe": "مقهى"
    }

    for item in result.get("elements", []):

        tags = item.get("tags", {})
        name = tags.get("name")

        if not name:
            continue

        category = tags.get("amenity", "restaurant")

        if item["type"] == "node":
            latitude = item.get("lat")
            longitude = item.get("lon")
        else:
            center = item.get("center", {})
            latitude = center.get("lat")
            longitude = center.get("lon")

        if latitude is None or longitude is None:
            continue

        unique_key = (name.strip(), round(latitude, 5), round(longitude, 5))

        if unique_key in seen:
            continue

        seen.add(unique_key)

        location = (
            tags.get("addr:suburb")
            or tags.get("addr:neighbourhood")
            or tags.get("addr:street")
            or "ضمن نطاق البحث حول حي الروضة، الرياض"
        )

        competitors.append({
            "name": name,
            "category": category_names.get(category, category),
            "location": location,
            "latitude": latitude,
            "longitude": longitude,
            "status": "تم الجلب من OpenStreetMap",
            "source": DATA_SOURCE,
            "osm_id": item.get("id"),
            "osm_type": item.get("type")
        })

    return competitors
