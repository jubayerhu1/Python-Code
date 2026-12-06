import os

import certifi
import requests
import streamlit as st
from dotenv import load_dotenv
from langchain import hub
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import tool
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_openai import ChatOpenAI


# Load environment variables
os.environ["SSL_CERT_FILE"] = certifi.where()
load_dotenv()


# Page setup
st.set_page_config(
    page_title="Weather Agent",
    page_icon="🌦️",
    layout="centered",
)


# Custom styling
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #e0f7fa 0%, #eef2ff 55%, #f8f7ff 100%);
        color: #15324b;
    }

    .main .block-container {
        max-width: 850px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1 {
        color: #075985;
        text-align: center;
    }

    .subtitle {
        color: #456579;
        text-align: center;
        margin-bottom: 1.5rem;
    }

    div[data-testid="stChatMessage"] {
        background-color: rgba(255, 255, 255, 0.78);
        border: 1px solid #c9e7ef;
        border-radius: 16px;
        padding: 0.6rem 0.8rem;
        margin-bottom: 0.6rem;
    }

    div[data-testid="stChatInput"] {
        border: 1px solid #7dd3fc;
        border-radius: 14px;
    }

    div.stButton > button {
        background-color: #0e7490;
        color: white;
        border: 0;
        border-radius: 10px;
        padding: 0.55rem 1rem;
        font-weight: 600;
    }

    div.stButton > button:hover {
        background-color: #155e75;
        color: white;
        border: 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# Read keys from the .env file
EURI_API_KEY = os.getenv("EURI_API_KEY")
EURI_BASE_URL = os.getenv("EURI_BASE_URL")
EURI_MODEL = os.getenv("EURI_MODEL", "gpt-4.1")

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")


# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []


# Header and reset button
title_col, button_col = st.columns([4, 1])

with title_col:
    st.title("🌦️ Weather Agent")

with button_col:
    st.write("")
    st.write("")
    if st.button("Reset chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.markdown(
    '<p class="subtitle">Ask about a city’s current weather or search for information.</p>',
    unsafe_allow_html=True,
)


# Check configuration before creating the agent
missing_keys = []

if not EURI_API_KEY:
    missing_keys.append("EURI_API_KEY")
if not EURI_BASE_URL:
    missing_keys.append("EURI_BASE_URL")
if not TAVILY_API_KEY:
    missing_keys.append("TAVILY_API_KEY")
if not WEATHER_API_KEY:
    missing_keys.append("WEATHER_API_KEY")

if missing_keys:
    st.error(
        "Add these missing values to your .env file: "
        + ", ".join(missing_keys)
    )
    st.stop()


# Define tools
search_tool = TavilySearchResults(max_results=2)


@tool
def get_weather_data(city: str) -> str:
    """Fetch current weather information for a city using Weatherstack."""
    url = "https://api.weatherstack.com/current"

    try:
        response = requests.get(
            url,
            params={
                "access_key": WEATHER_API_KEY,
                "query": city,
            },
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        return f"Could not fetch weather data for {city}: {exc}"

    if "current" not in data:
        error_message = data.get("error", {}).get(
            "info", "Weather data was not returned."
        )
        return f"Could not fetch weather data for {city}: {error_message}"

    current = data["current"]
    location = data.get("location", {}).get("name", city)
    description = current.get("weather_descriptions", ["Not available"])[0]

    return (
        f"City: {location}\n"
        f"Temperature: {current.get('temperature', 'Not available')}°C\n"
        f"Weather: {description}\n"
        f"Humidity: {current.get('humidity', 'Not available')}%"
    )


# Create the model and ReAct agent
llm = ChatOpenAI(
    model=EURI_MODEL,
    api_key=EURI_API_KEY,
    base_url=EURI_BASE_URL,
    temperature=0,
)

tools = [search_tool, get_weather_data]
prompt = hub.pull("hwchase17/react")

agent = create_react_agent(
    llm=llm,
    tools=tools,
    prompt=prompt,
)

agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=False,
    handle_parsing_errors=True,
)


# Display saved chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Get a new question and run the agent
user_prompt = st.chat_input("Ask about the weather in a city...")

if user_prompt:
    st.session_state.messages.append(
        {"role": "user", "content": user_prompt}
    )

    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        with st.spinner("Checking the weather and searching..."):
            try:
                result = agent_executor.invoke({"input": user_prompt})
                answer = result.get("output", "The agent did not return an answer.")
            except Exception as exc:
                answer = f"Sorry, the agent encountered an error: {exc}"

        st.markdown(answer)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer}
    )