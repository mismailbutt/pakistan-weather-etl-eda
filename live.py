"""OpenWeather pipeline (needs a key in .env): API -> Pydantic -> pandas -> CSV and SQLite."""
import os
import sqlite3
from typing import Optional

import pandas as pd
import requests
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

load_dotenv()
HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "live.csv")
DB = os.path.join(HERE, "weather.db")
BASE = "https://api.openweathermap.org/data/2.5/"


class LiveReading(BaseModel):
    city: str
    time: int
    temperature: float = Field(ge=-50, le=60)
    humidity: float = Field(ge=0, le=100)
    pm25: float = Field(ge=0)
    pm10: Optional[float] = Field(default=None, ge=0)


def get_json(path, params):
    r = requests.get(BASE + path, params=params, timeout=10)
    r.raise_for_status()
    return r.json()


def fetch(cities):
    """cities = {name: (lat, lon)}. Returns a clean DataFrame of current readings."""
    key = os.getenv("OPENWEATHER_KEY")
    if not key:
        raise RuntimeError("Add OPENWEATHER_KEY to your .env file.")
    good = []
    for city, (lat, lon) in cities.items():
        params = {"lat": lat, "lon": lon, "appid": key, "units": "metric"}
        try:
            w = get_json("weather", params)                                # extract
            a = get_json("air_pollution", params)["list"][0]["components"]
            row = LiveReading(city=city, time=w["dt"],                     # validate
                              temperature=w["main"]["temp"], humidity=w["main"]["humidity"],
                              pm25=a["pm2_5"], pm10=a.get("pm10"))
            good.append(row.model_dump())
        except (requests.RequestException, ValidationError, KeyError, IndexError) as e:
            print(f"  {city}: skipped ({type(e).__name__})")   # never print the URL, it has the key
    df = pd.DataFrame(good)
    if df.empty:
        return df
    # clean with pandas: Pakistan time, one decimal, no duplicates
    df["time"] = (pd.to_datetime(df["time"], unit="s", utc=True)
                  .dt.tz_convert("Asia/Karachi").dt.strftime("%Y-%m-%d %H:%M"))
    return df.round(1).drop_duplicates(subset=["city", "time"]).sort_values("city")


def save(df):
    """Add new readings to live.csv and to the 'live' table in weather.db."""
    if os.path.exists(CSV):
        df = pd.concat([pd.read_csv(CSV), df])
    df = df.drop_duplicates(subset=["city", "time"], keep="last")
    df.to_csv(CSV, index=False)
    conn = sqlite3.connect(DB)
    df.to_sql("live", conn, if_exists="replace", index=False)
    conn.close()
    return len(df)
