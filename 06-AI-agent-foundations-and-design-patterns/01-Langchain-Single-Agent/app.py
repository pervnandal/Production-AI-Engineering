import warnings

warnings.filterwarnings("ignore")

import os
import certifi
import streamlit as st
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch
import requests
from langchain.tools import tool
from langchain.agents import create_agent

# Loading env variable
os.environ["SSL_CERT_FILE"] = certifi.where()
load_dotenv()

if not os.getenv("GROQ_API_KEY"):
    print("Groq key not provided")
if not os.getenv("TAVILY_API_KEY"):
    print("Tavily key not provided")

# ==========================================
# STREAMLIT PAGE CONFIG
# ==========================================
st.set_page_config(page_title="Agentic AI Assistant", page_icon="🤖", layout="centered")

st.title("🤖 Agentic AI Assistant")
st.markdown("Search + Weather AI Agent using LangChain")

search_tool = TavilySearch(max_results=2)


@tool
def get_weather(city: str) -> str:
    """Get the current real weather for a given city using Open-Meteo API."""
    try:
        # Step 1: Geocode city → lat/lon
        geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        geo_resp = requests.get(geo_url, params={"name": city, "count": 1}).json()

        if not geo_resp.get("results"):
            return f"Could not find city: {city}"

        loc = geo_resp["results"][0]
        lat = loc["latitude"]
        lon = loc["longitude"]
        name = loc["name"]
        country = loc.get("country", "")

        # Step 2: Fetch current weather
        wx_url = "https://api.open-meteo.com/v1/forecast"
        wx_resp = requests.get(
            wx_url,
            params={
                "latitude": lat,
                "longitude": lon,
                "current_weather": True,
                "wind_speed_unit": "mph",
            },
        ).json()

        cw = wx_resp["current_weather"]
        temp = cw["temperature"]
        wind = cw["windspeed"]
        code = cw["weathercode"]

        # WMO weather code → human label
        weather_labels = {
            0: "Clear sky",
            1: "Mainly clear",
            2: "Partly cloudy",
            3: "Overcast",
            45: "Foggy",
            48: "Icy fog",
            51: "Light drizzle",
            61: "Slight rain",
            63: "Moderate rain",
            65: "Heavy rain",
            71: "Slight snow",
            73: "Moderate snow",
            80: "Slight showers",
            81: "Moderate showers",
            95: "Thunderstorm",
        }
        condition = weather_labels.get(code, f"Code {code}")

        return (
            f"🌍 {name}, {country}\n"
            f"🌡  Temperature : {temp}°C\n"
            f"💨 Wind speed  : {wind} mph\n"
            f"☁  Condition   : {condition}"
        )

    except Exception as e:
        return f"Weather fetch failed for {city}: {e}"


# ── Tool 2: Country Info via REST Countries (100% free, no key) ──
@tool
def get_country_info(country: str) -> str:
    """Get detailed information about a country: capital, population, currency, languages."""
    try:
        url = f"https://restcountries.com/v3.1/name/{country}"
        resp = requests.get(url).json()

        if isinstance(resp, dict) and resp.get("status") == 404:
            return f"Country not found: {country}"

        data = resp[0]
        name = data["name"]["common"]
        capital = data.get("capital", ["N/A"])[0]
        population = f"{data.get('population', 0):,}"
        region = data.get("region", "N/A")
        subregion = data.get("subregion", "N/A")

        currencies = ", ".join(
            f"{v['name']} ({v.get('symbol', '?')})"
            for v in data.get("currencies", {}).values()
        )
        languages = ", ".join(data.get("languages", {}).values())
        timezones = ", ".join(data.get("timezones", [])[:2])

        return (
            f"🌐 {name}\n"
            f"🏛  Capital    : {capital}\n"
            f"👥 Population : {population}\n"
            f"📍 Region     : {subregion}, {region}\n"
            f"💰 Currency   : {currencies}\n"
            f"🗣  Languages  : {languages}\n"
            f"🕐 Timezones  : {timezones}"
        )

    except Exception as e:
        return f"Country info fetch failed for {country}: {e}"


# LLM
llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)

tools = [search_tool, get_weather, get_country_info]

# React agent
agent = create_agent(
    llm,
    tools=tools,
    system_prompt=(
        "You are a helpful assistant. Use available tools whenever needed "
        "to answer accurately, then give a clear final answer."
    ),
)

# UI INPUT
user_query = st.text_input(
    "Enter your query:",
    placeholder="Example: Find the capital of India and current weather",
)

# RUN AGENT
if st.button("Run Agent"):
    if user_query:
        with st.spinner("Agent is thinking..."):
            try:
                response = agent.invoke(
                    {"messages": [{"role": "user", "content": user_query}]}
                )

                st.success("Response Generated")
                st.markdown("## Final Response")
                st.write(response["messages"][-1].content)

            except Exception as e:
                st.error(f"Error: {str(e)}")

    else:
        st.warning("Please enter a query")
