from mcp.server.fastmcp import FastMCP
import requests
import os
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP("Weather MCP Server")

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")


@mcp.tool()
def get_current_weather(city: str):
    URL = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"}
    response = requests.get(
        url=URL,
        params=params,
    )

    data = response.json()

    if response.status_code != 200:
        return data

    return {
        "city": data["name"],
        "temprature_c": data["main"]["temp"],
        "feels_like_c": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "condition": data["weather"][0]["description"],
        "wind_speed": data["wind"]["speed"],
    }


@mcp.tool()
def get_forcast(city: str):
    URL = "https://api.openweathermap.org/data/2.5/forecast"
    params = {"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"}
    response = requests.get(
        url=URL,
        params=params,
    )

    data = response.json()
    forecast = []

    # Return first 5 entries
    for item in data["list"][:5]:
        forecast.append(
            {
                "datetime": item["dt_text"],
                "temprature": item["main"]["temp"],
                "waether": item["weather"][0]["description"],
            }
        )

    return {"city": city, "forecast": forecast}


if __name__ == "__main__":
    mcp.run()
