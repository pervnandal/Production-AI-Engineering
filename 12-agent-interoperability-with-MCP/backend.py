import json
import operator
import os, asyncio
import uuid
from typing import Annotated, TypedDict

import certifi
import psycopg
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from psycopg.rows import dict_row

# from tools.flight_tool import search_flights
# from tools.tavily_tool import tavily_search
from mcp_client import (
    tavily_mcp_search,
    aviation_mcp_call,
    extract_destination,
    weather_mcp_search,
    forecast_mcp_search,
)

load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("Groq API key is missing. Add GROQ_API_KEY to your .env")


def get_database_url() -> str:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("Database URL is missing. Add DATABASE_URL to your .env")

    if "sslmode=" not in database_url:
        separator = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{separator}sslmode=require"
    return database_url


def _stringify(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, indent=2, ensure_ascii=False, default=str)


# LLM
llm = ChatGroq(model=os.getenv("GROQ_MODEL"), api_key=GROQ_API_KEY)
llm2 = ChatGroq(model="OPENAI/gpt-oss-20b", api_key=GROQ_API_KEY)


# State
class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: int
    weather_results: str


# Flight Agent
# def flight_agent(state: TravelState) -> dict:
#     query = state["user_query"]
#     flight_data = _stringify(search_flights(query))

#     return {
#         "flight_results": flight_data,
#         "messages": [AIMessage(content="Flight results fetched.")],
#         "llm_calls": state.get("llm_calls", 0) + 1,
#     }


FLIGHT_AGENT_PROMPT = """
You are a travel flight expert.

User Query:
{query}

Airport Information:
{airport_data}

Airline Information:
{airline_data}

Generate:

1. Likely departure airport
2. Likely arrival airport
3. Airlines serving this route
4. Typical flight duration
5. Estimated airfare range
6. Peak season pricing warning
7. Booking advice

Return concise travel guidance.
"""


def flight_agent(state: TravelState):
    print("Inside flight agent\n")
    query = state["user_query"]

    try:
        airports = asyncio.run(aviation_mcp_call("list_airports"))
        airlines = asyncio.run(aviation_mcp_call("list_airlines"))

        print(f"Airports: {airports}")
        print(f"Airlines: {airlines}")

        prompt = FLIGHT_AGENT_PROMPT.format(
            query=query,
            airport_data=str(airports)[:3000],
            airline_data=str(airlines)[:3000],
        )
        response = llm2.invoke(
            [
                SystemMessage(content="You are an expert tarvel planner"),
                HumanMessage(content=prompt),
            ]
        )
        flight_data = response.content
    except Exception as e:
        print(f"Flight information unavailable: {str(e)}")

    return {
        "flight_results": flight_data,
        "messages": [AIMessage(content="Flight recommendations generated")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# Hotel Agent
def hotel_agent(state: TravelState) -> dict:
    query = f"Best hotels for {state['user_query']}"
    hotel_results = asyncio.run(tavily_mcp_search(query))

    return {
        "hotel_results": hotel_results,
        "messages": [AIMessage(content="Hotel information fetched.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


def weather_agent(state: TravelState):
    city = extract_destination(state["user_query"])
    weather_data = asyncio.run(weather_mcp_search(city))
    forecast_data = asyncio.run(forecast_mcp_search(city))

    return {
        "weather_results": f"""
            Current Weather: {weather_data}
            
            Forecast: {forecast_data}
        """,
        "messages": [AIMessage(content="Weather information fetched")],
    }


# Itinerary Agent
def itinerary_agent(state: TravelState) -> dict:
    prompt = f"""
Create a detailed, realistic travel itinerary.

User Request: {state['user_query']}
Flight Results: {state['flight_results']}
Hotel Results: {state['hotel_results']}
Weather Results: {state['weather_results']}

Requirements:
- Practical daily pacing with morning, afternoon, and evening blocks.
- Budget-aware transport and meal suggestions.
"""
    res = llm2.invoke(
        [
            SystemMessage(content="You are an expert travel planner."),
            HumanMessage(content=prompt),
        ]
    )

    return {
        "itinerary": res.content,
        "messages": [res],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# Final Response Agent
def final_agent(state: TravelState) -> dict:
    final_prompt = f"""
Generate the final travel plan for the user in clean, well-structured Markdown.

User Request: {state['user_query']}
Flights Data: {state['flight_results']}
Hotels Data: {state['hotel_results']}
Weather Data: {state['weather_results']}
Draft Itinerary: {state['itinerary']}

You MUST use these exact level-2 Markdown headings (##):

Format the final answer beautifully using these sections:

## 1. Trip Summary
## 2. Flight Information
## 3. Hotel Suggestions
## 4. Weather Information
## 5. Day-by-Day Itinerary
## 6. Estimated Budget
## 7. Final Recommendations


Important:
- Be clear and practical.
- Mention that live flight API may not provide ticket prices if pricing is unavailable.
- Include weather-based travel advice.
- Keep the response useful for real travel planning.

Rules:
- Do not wrap the response in code fences.
- Keep formatting clean, scannable, and practical for real travel planning.
"""
    res = llm.invoke(
        [
            SystemMessage(
                content="You are a professional AI travel planner and booking assistant."
            ),
            HumanMessage(content=final_prompt),
        ]
    )

    return {
        "messages": [res],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# Graph
builder = StateGraph(TravelState)
builder.add_node("flight_agent", flight_agent)
builder.add_node("hotel_agent", hotel_agent)
builder.add_node("weather_agent", weather_agent)
builder.add_node("itinerary_agent", itinerary_agent)
builder.add_node("final_agent", final_agent)

builder.add_edge(START, "flight_agent")
builder.add_edge("flight_agent", "hotel_agent")
builder.add_edge("hotel_agent", "weather_agent")
builder.add_edge("weather_agent", "itinerary_agent")
builder.add_edge("itinerary_agent", "final_agent")
builder.add_edge("final_agent", END)

# PostgreSQL checkpointer
DATABASE_URL = get_database_url()
_conn = psycopg.connect(DATABASE_URL, autocommit=True, row_factory=dict_row)
checkpointer = PostgresSaver(_conn)
checkpointer.setup()

travel_graph = builder.compile(checkpointer=checkpointer)


# Streaming generator for FastAPI
def run_travel_agent(user_input: str, thread_id: str | None = None):
    if not thread_id:
        thread_id = f"user_{uuid.uuid4().hex}"

    config = {"configurable": {"thread_id": thread_id}}

    inputs = {
        "messages": [HumanMessage(content=user_input)],
        "user_query": user_input,
        "flight_results": "",
        "hotel_results": "",
        "weather_results":"",
        "itinerary": "",
        "llm_calls": 0,
    }

    yield {"type": "meta", "thread_id": thread_id}

    try:
        for mode, chunk in travel_graph.stream(
            inputs,
            config=config,
            stream_mode=["updates", "messages"],
        ):
            if mode == "updates":
                for node_name, node_output in chunk.items():
                    payload = {"type": "status", "node": node_name}
                    if isinstance(node_output, dict):
                        if "llm_calls" in node_output:
                            payload["llm_calls"] = node_output["llm_calls"]
                        if node_output.get("flight_results"):
                            payload["flight_results"] = node_output["flight_results"]
                        if node_output.get("hotel_results"):
                            payload["hotel_results"] = node_output["hotel_results"]
                        if node_output.get("weather_results"):
                            payload["weather_results"] = node_output["weather_results"]
                    yield payload

            elif mode == "messages":
                msg_chunk, metadata = chunk
                if metadata.get("langgraph_node") == "final_agent" and getattr(
                    msg_chunk, "content", None
                ):
                    yield {"type": "token", "content": msg_chunk.content}

        yield {"type": "done", "thread_id": thread_id}

    except Exception as exc:
        yield {"type": "error", "message": str(exc)}
