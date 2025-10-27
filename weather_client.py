import requests
from datetime import datetime
from configuration import API_KEY, BASE_URL, CACHE_TTL

class WeatherClient:
    def __init__(self):
        self.api_key = API_KEY
        self.cache = {}

    def fetch_weather(self, city):
        # Return from cache if still valid
        if city in self.cache:
            cached = self.cache[city]
            if (datetime.now() - cached["time"]).seconds < CACHE_TTL:
                return cached["data"]

        try:
            current = self._get_current_weather(city)
            forecast = self._get_forecast(city)
            data = {"current": current, "forecast": forecast}

            self.cache[city] = {"data": data, "time": datetime.now()}
            return data

        except requests.exceptions.RequestException:
            raise ConnectionError("Network or API error occurred")
        except Exception:
            raise RuntimeError("Unexpected error occurred")

    def _get_current_weather(self, city):
        url = f"{BASE_URL}weather?q={city}&appid={self.api_key}&units=metric"
        res = requests.get(url)
        res.raise_for_status()
        return res.json()

    def _get_forecast(self, city):
        url = f"{BASE_URL}forecast?q={city}&appid={self.api_key}&units=metric"
        res = requests.get(url)
        res.raise_for_status()
        return res.json()
