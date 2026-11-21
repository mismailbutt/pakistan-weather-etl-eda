import requests
import pandas as pd

# 5 Pakistani cities coordinates as per project requirements
CITIES = {
    "Lahore": {"lat": 31.5204, "lon": 74.3587},
    "Karachi": {"lat": 24.8607, "lon": 67.0011},
    "Islamabad": {"lat": 33.6844, "lon": 73.0479},
    "Peshawar": {"lat": 34.0151, "lon": 71.5249},
    "Quetta": {"lat": 30.1798, "lon": 66.9750}
}

def get_city_data(city_name: str, lat: float, lon: float) -> pd.DataFrame:
    """
    Extracts hourly weather data from the Open-Meteo API[cite: 3]
    and returns it as a Pandas DataFrame[cite: 3].
    """
    print(f"Fetching data for {city_name}...")
    
    # Open-Meteo API endpoint
    url = f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=2024-01-01&end_date=2024-01-05&hourly=temperature_2m,rain"
    
    # Sending HTTP GET request
    response = requests.get(url)
    data = response.json()
    
    # Parsing hourly data into a Pandas DataFrame
    hourly_data = data.get("hourly", {})
    df = pd.DataFrame({
        "time": hourly_data.get("time", []),
        "temperature": hourly_data.get("temperature_2m", []),
        "rain": hourly_data.get("rain", []),
        "city": city_name
    })
    
    return df

if __name__ == "__main__":
    # Test execution for Lahore
    df_lahore = get_city_data("Lahore", CITIES["Lahore"]["lat"], CITIES["Lahore"]["lon"])
    print(df_lahore.head())