from googlesearch import search
from groq import Groq
from json import load, dump
import datetime
from dotenv import dotenv_values
import yfinance as yf
import requests

# Load environment variables
env_vars = dotenv_values(".env")
Username = env_vars.get("Username")
Assistantname = env_vars.get("Assistantname")
GroqAPIKey = env_vars.get("GroqAPIKey")
WEATHER_API_KEY = env_vars.get("WEATHER_API_KEY")

client = Groq(api_key=GroqAPIKey)

# System instruction (static rule)
System = f"""Hello, I am {Username}. You are a highly accurate chatbot named {Assistantname}.
Always answer in a professional, clear, properly punctuated manner.
Use ONLY the data provided in the messages. No hallucinations.
"""

# Load chat log
try:
    with open(r"Data\ChatLog.json", "r") as f:
        messages = load(f)
except:
    messages = []
    with open(r"Data\ChatLog.json", "w") as f:
        dump(messages, f)

import re
def extract_city(query: str):
    q = query.lower()
    match = re.search(r"(?:weather|temperature|climate)\s+(?:in|of|at)\s+([a-zA-Z\s]+)", q)
    if match:
        city = match.group(1).strip(" ?.!,")
        return city.title()

    return q.split()[-1].title()


def GoogleSearch(query):
    try:
        results = list(search(query, advanced=True, num_results=5))
        Answer = f"The search results for '{query}' are:\n[start]\n"
        for i in results:
            Answer += f"Title: {i.title}\nDescription: {i.description}\n\n"
        Answer += "[end]"
        return Answer
    except:
        return f"No search results available for '{query}'."

COMPANY_TICKERS = {
    "tcs": "TCS.NS",
    "reliance": "RELIANCE.NS",
    "infosys": "INFY.NS",
    "hdfc": "HDFC.NS",
    "hdfc bank": "HDFCBANK.NS",
    "icici": "ICICIBANK.NS",
    "icici bank": "ICICIBANK.NS",
    "kotak mahindra": "KOTAKBANK.NS",
    "lt": "LT.NS",
    "mahindra": "M&M.NS",
    "bharti airtel": "BHARTIARTL.NS",
    "wipro": "WIPRO.NS",
    "adani enterprises": "ADANIENT.NS",
    "dr reddy": "DRREDDY.NS",
    "maruti": "MARUTI.NS",

    "apple": "AAPL",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "amazon": "AMZN",
    "tesla": "TSLA",
    "meta": "META",
    "netflix": "NFLX",
    "nvidia": "NVDA",
    "intel": "INTC",
}

def LiveStockPrice(query):
    q = query.lower()

    for company, ticker in COMPANY_TICKERS.items():
        if company in q:
            try:
                data = yf.Ticker(ticker).history(period="1d")
                if data.empty:
                    return None
                price = data["Close"].iloc[-1]
                return f"The current stock price of {company.title()} is ₹{price:.2f}."
            except:
                return None

    return None


def LiveWeatherInfo(query: str):
    if not WEATHER_API_KEY:
        return None

    city = extract_city(query)

    try:
        url = (
            "https://api.openweathermap.org/data/2.5/weather"
            f"?q={city}&appid={WEATHER_API_KEY}&units=metric"
        )

        res = requests.get(url, timeout=5)
        data = res.json()

        if data.get("cod") != 200:
            return None

        temp = data["main"]["temp"]
        desc = data["weather"][0]["description"]

        return (
            f"Here is real-time weather data:\n"
            f"City: {city}\n"
            f"Temperature: {temp:.1f}°C\n"
            f"Condition: {desc}."
        )
    except:
        return None

def AnswerModifier(Answer):
    lines = Answer.split('\n')
    clean = [l for l in lines if l.strip()]
    return "\n".join(clean)

def RealtimeSearchEngine(prompt):
    global messages

    with open(r"Data\ChatLog.json", "r") as f:
        messages = load(f)

    messages.append({"role": "user", "content": prompt})

    live_data = (
        LiveStockPrice(prompt)
        or LiveWeatherInfo(prompt)
        or GoogleSearch(prompt)
    )

    messages.append({"role": "system", "content": f"[WEATHER_DATA]\n{live_data}"})

    now = datetime.datetime.now()
    realtime_info = (
        f"Today's Information:\n"
        f"Day: {now.strftime('%A')}\n"
        f"Date: {now.strftime('%d %B %Y')}\n"
        f"Time: {now.strftime('%H:%M:%S')}\n"
    )

    messages.append({"role": "assistant", "content": realtime_info})

    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": System}] + messages,
        max_tokens=2048,
        temperature=0.7
    )

    Answer = completion.choices[0].message.content
    Answer = AnswerModifier(Answer)

    messages.append({"role": "assistant", "content": Answer})

    with open(r"Data\ChatLog.json", "w") as f:
        dump(messages, f, indent=4)

    return Answer

if __name__ == "__main__":
    while True:
        prompt = input("Enter Your Query: ")
        print(RealtimeSearchEngine(prompt))
