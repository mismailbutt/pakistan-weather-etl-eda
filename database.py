import sqlite3
import pandas as pd
from extractor import get_city_data, CITIES

def save_data_to_db():
    # SQLite database connection banana
    conn = sqlite3.connect("weather.db")
    
    # Lahore ka data fetch karna extractor file se
    df = get_city_data("Lahore", CITIES["Lahore"]["lat"], CITIES["Lahore"]["lon"])
    
    # DataFrame ko SQLite table mein save karna
    df.to_sql("weather_table", conn, if_exists="replace", index=False)
    
    conn.close()
    print("Data saved successfully in DataBase")

if __name__ == "__main__":
    save_data_to_db()