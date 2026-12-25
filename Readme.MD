# Pakistan Weather and Air Quality: ETL + EDA Pipeline

If you want to know the weather or air quality of a Pakistani city on a particular day, it is not easy to find. The data is spread across different places and is often messy. Our project makes this simple: you pick a city and a date, and you see the weather and air quality for that day.

## Dataset
We use the Open-Meteo API. We picked it because it is free, needs no API key, and gives a lot of hourly data. We collect data for five cities (Lahore, Karachi, Islamabad, Peshawar and Quetta) from January 2024 to December 2025. The same data can be reused in our other projects.

We also use the OpenWeather API for current readings. It needs an API key, stored in `.env`.

## API key
We chose Open-Meteo for the 2024-2025 data because it is free and public and needs no key for our use. We also use an API key, stored in `.env`, for current data from OpenWeather.

## Pipeline
- **Extract:** pull weather and air quality data from the API (`etl.py`). The API URLs are stored in a `.env` file, not in the code.
- **Transform:** check every row with Pydantic and clean it with pandas (`etl.py`).
- **Load:** save the data in a SQLite database, `weather.db`, and also as a CSV file, `weather.csv` (`etl.py`). We chose SQLite because it is simple, needs no server, and is easy to share with the team.

- **Current data:** `live.py` gets OpenWeather readings, checks them with Pydantic, cleans them with pandas and saves them to `live.csv` and the `live` table.

## EDA (`eda.ipynb`)
Missing values and outliers, temperature and rain over time, comparison of the cities, and the relation between weather and air quality. All shown with charts inside the notebook.

## Web app (`app.py`)
A Flask page with six tabs: City and date, Trends, Compare cities, Weather vs air, Data quality and Live now.

## How to run
1. Install the libraries:
   `pip install -r requirements.txt`
2. Copy `.env.example` to a new file named `.env` and add your own `OPENWEATHER_KEY`
3. Run the pipeline:
   `python etl.py`
4. Open the notebook:
   `jupyter notebook eda.ipynb`
5. Start the web app:
   `python app.py`

Note: Open-Meteo needs no key, so `.env` stores its URLs. The OpenWeather key is also in `.env`, which is never uploaded to GitHub.
## Contributors
- Muhammad Ismail Butt (2025-AI-416)
- Rao Ashir Mehmood (2025-AI-423)
- Muhammad Usharib (2025-AI-394)
- Karam Elahi (2025-AI-413)

