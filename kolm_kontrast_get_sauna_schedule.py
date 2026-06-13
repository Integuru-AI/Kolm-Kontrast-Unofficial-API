from curl_cffi import requests
from datetime import date

def run(headers, user_input):
    """View the sauna booking schedule for a given date or date range."""
    # Parse date inputs - default to today
    start_date = user_input.get("start_date") or user_input.get("date")
    end_date = user_input.get("end_date")

    if not start_date:
        start_date = date.today().isoformat()

    if not end_date:
        end_date = start_date

    try:
        data = _fetch_schedule(headers, start_date, end_date)
    except PermissionError as e:
        return {"status_code": 401, "body": {"error": str(e)}}
    except RuntimeError as e:
        return {"status_code": int(str(e).split("|")[0]) if "|" in str(e) else 500, "body": {"error": str(e).split("|")[-1]}}

    # Simplify the response for readability
    classes = []
    for c in data.get("results", []):
        class_entry = {
            "id": c.get("id"),
            "name": c.get("name"),
            "start_date": c.get("start_date"),
            "start_time": c.get("start_time"),
            "start_datetime": c.get("start_datetime"),
            "available_spot_count": c.get("available_spot_count"),
            "capacity": c.get("capacity"),
            "is_cancelled": c.get("is_cancelled"),
            "is_user_reserved": c.get("is_user_reserved"),
            "is_user_waitlisted": c.get("is_user_waitlisted"),
            "class_type": {
                "id": c.get("class_type", {}).get("id"),
                "name": c.get("class_type", {}).get("name"),
                "duration": c.get("class_type", {}).get("duration"),
                "description": c.get("class_type", {}).get("description"),
            },
            "location": {
                "id": c.get("location", {}).get("id"),
                "name": c.get("location", {}).get("name"),
            },
            "instructors": [
                {"id": i.get("id"), "name": i.get("name")}
                for i in c.get("instructors", [])
            ],
            "class_tags": [
                {"id": t.get("id"), "name": t.get("name")}
                for t in c.get("class_tags", [])
            ],
        }
        classes.append(class_entry)

    return {
        "status_code": 200,
        "body": {
            "count": data.get("count", len(classes)),
            "start_date": start_date,
            "end_date": end_date,
            "classes": classes,
        },
    }

# === PRIVATE ===

def _fetch_schedule(headers, start_date, end_date):
    """Fetch schedule data from the API."""
    base_url = BASE_URL

    # Region 48541 = Vancouver (only region available)
    region = "48541"

    req_headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US",
        "Authorization": headers.get("Authorization", "Bearer null"),
        "Origin": "https://kolmkontrast.marianaiframes.com",
        "Referer": "https://kolmkontrast.marianaiframes.com/",
    }
    if headers.get("Cookie"):
        req_headers["Cookie"] = headers["Cookie"]

    response = requests.get(
        f"{base_url}/api/customer/v1/classes",
        params={
            "min_start_date": start_date,
            "max_start_date": end_date,
            "page_size": 500,
            "region": region,
        },
        headers=req_headers,
        impersonate="chrome131",
        timeout=30,
    )

    if response.status_code == 401:
        raise PermissionError("Session expired")

    if response.status_code == 403:
        if "1010" in response.text or "cf-" in response.text.lower():
            raise PermissionError("Session expired - Cloudflare cookie needs refresh")
        raise RuntimeError("403|Access denied")

    if response.status_code != 200:
        raise RuntimeError(f"{response.status_code}|API returned {response.status_code}")

    return response.json()
