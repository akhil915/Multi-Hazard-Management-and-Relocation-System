
import requests
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET

GDACS_URL = (
    "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"
)


def get_recent_disasters(days: int = 30):

    if not 1 <= days <= 90:
        raise ValueError("Days must be between 1 and 90")

    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)

    params = {
        "eventlist": "TC;FL;EQ",
        "fromdate": start.strftime("%Y-%m-%d"),
        "todate": end.strftime("%Y-%m-%d"),
        "alertlevel": "red;orange"
    }

    try:
        response = requests.get(
            GDACS_URL,
            params=params,
            timeout=25,
            headers={"User-Agent": "TrinetraStudentProject/1.0"}
        )
        response.raise_for_status()

        data = response.json()

        return {
            "status": "success",
            "source": "GDACS",
            "retrieved_at": end.isoformat(),
            "period_days": days,
            "data": data
        }

    except (requests.RequestException, ValueError) as error:
        raise RuntimeError(
            f"GDACS alert service unavailable: {error}"
        ) from error




def get_imd_district_warnings():

    url = "https://cap-sources.s3.amazonaws.com/in-imd-en/rss.xml"

    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()

        root = ET.fromstring(response.content)

        alerts = []

        for item in root.iter():
            if item.tag.split("}")[-1].lower() not in ("item", "entry"):
                continue

            alert = {}

            for child in item:
                key = child.tag.split("}")[-1].lower()
                value = child.text.strip() if child.text else ""

                if key in ("title", "description", "link",
                           "pubdate", "updated", "id"):
                    alert[key] = value

            if alert:
                alerts.append(alert)

        return {
            "status": "success",
            "source": "IMD CAP Public RSS Feed",
            "count": len(alerts),
            "alerts": alerts
        }

    except (requests.RequestException, ET.ParseError) as error:
        raise RuntimeError(
            f"IMD public warning feed unavailable: {error}"
        ) from error
