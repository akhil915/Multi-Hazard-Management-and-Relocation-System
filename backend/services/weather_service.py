
import requests
from datetime import datetime, timedelta

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherService:

    def get_live_weather(self, lat: float, lon: float, fallback_data=None):

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid latitude or longitude")

        params = {
            "latitude": lat,
            "longitude": lon,
            "current": (
                "temperature_2m,relative_humidity_2m,"
                "apparent_temperature,precipitation,rain,"
                "weather_code,wind_speed_10m,wind_direction_10m,"
                "wind_gusts_10m"
            ),
            "hourly": "precipitation",
            "past_days": 1,
            "daily": (
                "precipitation_sum,"
                "precipitation_probability_max,"
                "temperature_2m_max,"
                "temperature_2m_min,"
                "wind_speed_10m_max"
            ),
            "forecast_days": 3,
            "timezone": "auto"
        }

        try:
            response = requests.get(
                OPEN_METEO_URL,
                params=params,
                timeout=15
            )
            response.raise_for_status()
            data = response.json()

            current = data["current"]
            daily = data["daily"]

            # Calculate actual accumulated rainfall over the previous 24 hours
            hourly = data.get("hourly", {})
            hourly_times = hourly.get("time", [])
            hourly_rainfall = hourly.get("precipitation", [])

            current_time = datetime.fromisoformat(current["time"])
            start_time = current_time - timedelta(hours=24)

            rainfall_24h = sum(
                value for timestamp, value in zip(hourly_times, hourly_rainfall)
                if value is not None
                and start_time < datetime.fromisoformat(timestamp) <= current_time
            )

            return {
                "status": "success",
                "is_live": True,
                "source": "Open-Meteo",
                "data_type": "Model-based current conditions and forecast",
                "latitude": data.get("latitude"),
                "longitude": data.get("longitude"),
                "timezone": data.get("timezone"),

                "current": {
                    "time": current.get("time"),
                    "temperature_c": current.get("temperature_2m"),
                    "feels_like_c": current.get("apparent_temperature"),
                    "humidity_percent": current.get("relative_humidity_2m"),
                    "precipitation_mm": current.get("precipitation"),
                    "rain_mm": current.get("rain"),
                    "weather_code": current.get("weather_code"),
                    "wind_speed_kmh": current.get("wind_speed_10m"),
                    "wind_direction_degrees": current.get("wind_direction_10m"),
                    "wind_gusts_kmh": current.get("wind_gusts_10m"),
                    "rainfall_24h_mm": round(rainfall_24h, 2)
                },

                "daily_forecast": [
                    {
                        "date": daily["time"][i],
                        "precipitation_sum_mm": daily["precipitation_sum"][i],
                        "precipitation_probability_percent":
                            daily["precipitation_probability_max"][i],
                        "temperature_max_c": daily["temperature_2m_max"][i],
                        "temperature_min_c": daily["temperature_2m_min"][i],
                        "wind_speed_max_kmh": daily["wind_speed_10m_max"][i]
                    }
                    for i in range(len(daily["time"]))
                ]
            }

        except (requests.RequestException, KeyError, ValueError) as error:
            raise RuntimeError(
                f"Weather data unavailable: {error}"
            ) from error

    def get_historical_rainfall(self, lat: float, lon: float,
                                start_date: str, end_date: str):

        from datetime import date

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid coordinates")

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

        if start > end:
            raise ValueError("Start date must be before end date")

        url = "https://archive-api.open-meteo.com/v1/archive"

        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "daily": "precipitation_sum,rain_sum,precipitation_hours",
            "timezone": "auto"
        }

        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            daily = data["daily"]
            rainfall = daily["precipitation_sum"]

            valid_values = [x for x in rainfall if x is not None]

            return {
                "status": "success",
                "source": "Open-Meteo Historical Weather API",
                "dataset": "Weather reanalysis",
                "latitude": data.get("latitude"),
                "longitude": data.get("longitude"),
                "timezone": data.get("timezone"),
                "period": {
                    "start": start_date,
                    "end": end_date
                },
                "summary": {
                    "total_precipitation_mm": round(sum(valid_values), 2),
                    "average_daily_precipitation_mm": (
                        round(sum(valid_values) / len(valid_values), 2)
                        if valid_values else None
                    ),
                    "maximum_daily_precipitation_mm": (
                        max(valid_values) if valid_values else None
                    ),
                    "days_with_rain": sum(
                        1 for x in valid_values if x > 0
                    )
                },
                "daily": daily
            }

        except (requests.RequestException, KeyError, ValueError) as error:
            raise RuntimeError(
                f"Historical rainfall unavailable: {error}"
            ) from error


weather_service = WeatherService()
