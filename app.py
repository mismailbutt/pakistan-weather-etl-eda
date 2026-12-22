import base64, io, os, sqlite3
from functools import lru_cache
    
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
import pandas as pd
import seaborn as sns
from flask import Flask, render_template, request

import live

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weather.db")

# city: (latitude, longitude, chart color)
CITIES = {"Lahore": (31.55, 74.34, "#d1495b"), "Karachi": (24.86, 67.01, "#00798c"),
          "Islamabad": (33.68, 73.05, "#3a7d44"), "Peshawar": (34.01, 71.52, "#8a5fbf"),
          "Quetta": (30.18, 66.99, "#c97b00")}
COLORS = {c: v[2] for c, v in CITIES.items()}
METRICS = {"temperature": "Temperature (°C)", "rain": "Rain (mm)", "humidity": "Humidity (%)",
           "wind": "Wind (km/h)", "pm25": "PM2.5 (µg/m³)", "pm10": "PM10 (µg/m³)", "aqi": "US AQI"}
TABS = {"day": "City and date", "trends": "Trends", "compare": "Compare cities",
        "relation": "Weather vs air", "quality": "Data quality", "live": "Live now"}
LEVELS = [(50, "Good", "#2e8b57"), (100, "Moderate", "#b58900"),
          (150, "Unhealthy for sensitive groups", "#d9730d"), (200, "Unhealthy", "#c0392b"),
          (300, "Very unhealthy", "#7d3c98"), (10000, "Hazardous", "#7b1f2b")]

conn = sqlite3.connect(DB)
DF = pd.read_sql("SELECT * FROM readings", conn)
conn.close()
DF["month"] = DF["date"].str[:7]


def level(aqi):
    return next((name, color) for limit, name, color in LEVELS if aqi <= limit)


def png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    return base64.b64encode(buf.getvalue()).decode()


def chart(title, size=(10, 3.6)):
    fig = Figure(figsize=size)
    ax = fig.subplots()
    ax.set_title(title, loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


@lru_cache(maxsize=64)
def day_charts(city, date):
    d = DF[(DF.city == city) & (DF.date == date)]
    hours = d["time"].str[11:13].astype(int)
    out = []
    for col in ["temperature", "rain", "pm25"]:
        fig, ax = chart(METRICS[col] + " by hour", (10, 2.8))
        if col == "rain":
            ax.bar(hours, d[col], color="#00798c")
            ax.set_ylim(0, max(1, d[col].max() * 1.2))
        else:
            ax.plot(hours, d[col], color=COLORS[city], linewidth=2.5, marker="o")
        ax.set_xticks(range(0, 24, 2))
        out.append(png(fig))
    return out


@lru_cache(maxsize=16)
def trend_chart(col):
    how = "sum" if col == "rain" else "mean"
    m = DF.groupby(["month", "city"])[col].agg(how).unstack()
    fig, ax = chart(f"Monthly {'total' if how == 'sum' else 'average'}: {METRICS[col]}", (11, 4.5))
    for c in CITIES:
        ax.plot(m.index, m[c], label=c, color=COLORS[c], linewidth=2)
    ax.tick_params(axis="x", rotation=60)
    ax.legend(ncol=5, frameon=False)
    return png(fig)


@lru_cache(maxsize=1)
def compare_charts():
    g = DF.groupby("city")
    out = []
    for col in ["temperature", "rain", "pm25", "aqi"]:
        v = (g[col].sum() / 2 if col == "rain" else g[col].mean()).sort_values(ascending=False)
        title = "Average yearly rain (mm)" if col == "rain" else "Average " + METRICS[col]
        fig, ax = chart(title, (5.4, 3.4))
        bars = ax.bar(v.index, v, color=[COLORS[c] for c in v.index])
        ax.bar_label(bars, fmt="%.0f" if col in ("rain", "aqi") else "%.1f")
        ax.tick_params(axis="x", rotation=30)
        out.append(png(fig))
    return out


@lru_cache(maxsize=8)
def relation_charts(city):
    d = DF if city == "All" else DF[DF.city == city]
    fig, ax = chart(f"Correlation: {city} cities" if city == "All" else f"Correlation: {city}", (7, 5))
    sns.heatmap(d[list(METRICS)].corr(), annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, ax=ax)
    out = [png(fig)]
    daily = d.groupby(["city", "date"])[["temperature", "humidity", "wind", "pm25"]].mean()
    for col in ["temperature", "humidity", "wind"]:
        fig, ax = chart(f"Daily PM2.5 vs {METRICS[col]}", (5.4, 3.4))
        ax.scatter(daily[col], daily["pm25"], s=7, alpha=0.35, color="#00798c")
        ax.set_xlabel(METRICS[col])
        out.append(png(fig))
    return out


@lru_cache(maxsize=1)
def quality():
    rows = []
    for col, label in METRICS.items():
        q1, q3 = DF[col].quantile([0.25, 0.75])
        outliers = ((DF[col] < q1 - 1.5 * (q3 - q1)) | (DF[col] > q3 + 1.5 * (q3 - q1))).sum()
        rows.append((label, int(DF[col].isna().sum()), int(outliers), DF[col].min(), DF[col].max()))
    fig, ax = chart("PM2.5 outliers by city", (10, 4))
    sns.boxplot(data=DF, x="city", y="pm25", hue="city", palette=COLORS, ax=ax, fliersize=2)
    return rows, png(fig)


def live_reading(city):
    try:
        df = live.fetch({city: CITIES[city][:2]})
    except RuntimeError as e:
        return None, str(e)
    if df.empty:
        return None, "Live data could not be loaded. Check your key and internet connection."
    return df.to_dict("records")[0], None


@app.route("/")
def home():
    tab = request.args.get("tab", "day")
    tab = tab if tab in TABS else "day"
    city = request.args.get("city", "Lahore")
    city = city if city in CITIES or (city == "All" and tab == "relation") else "Lahore"
    date = request.args.get("date", "2025-12-31")
    metric = request.args.get("metric", "temperature")
    metric = metric if metric in METRICS else "temperature"
    data = {"tab": tab, "tabs": TABS, "city": city, "date": date, "metric": metric,
            "metrics": METRICS, "cities": list(CITIES)}

    if tab == "day":
        d = DF[(DF.city == city) & (DF.date == date)]
        if not d.empty:
            name, color = level(d.aqi.mean())
            data.update(
                aqi=round(d.aqi.mean()), level=name, color=color,
                marker=min(d.aqi.mean() / 300 * 100, 100), charts=day_charts(city, date),
                cards=[("Average temperature", f"{d.temperature.mean():.1f} °C"),
                       ("Low and high", f"{d.temperature.min():.1f} to {d.temperature.max():.1f} °C"),
                       ("Total rain", f"{d.rain.sum():.1f} mm"),
                       ("Humidity", f"{d.humidity.mean():.0f} %"),
                       ("Wind", f"{d.wind.mean():.1f} km/h"),
                       ("PM2.5", f"{d.pm25.mean():.1f} µg/m³")],
                rows=d[["time", "temperature", "humidity", "rain", "wind", "pm25", "aqi"]].values.tolist())
    elif tab == "trends":
        data["charts"] = [trend_chart(metric)]
    elif tab == "compare":
        data["charts"] = compare_charts()
    elif tab == "relation":
        data["charts"] = relation_charts(city)
    elif tab == "quality":
        data["table"], box = quality()
        data.update(charts=[box], total=len(DF))
    else:
        data["reading"], data["error"] = live_reading(city)
    return render_template("index.html", **data)


if __name__ == "__main__":
    app.run(debug=True)
