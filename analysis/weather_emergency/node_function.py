import os
import requests
import json
import smtplib

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from datetime import datetime
from typing import Dict, Literal
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


from config import WeatherState, llm


DISASTER_TYPES = ["Hurricane", "Flood", "Heatwave", "Severe Storm", "Winter Storm", "No Immediate Threat"]
SEVERITY_LEVELS = ["Critical", "High", "Medium", "Low"]


def _to_text(value) -> str:
    """Make sure any value (str / list of content blocks / None) becomes a plain string."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict):
                parts.append(item.get("text", ""))
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(value)


def _normalize_label(raw: str, allowed: list, default: str) -> str:
    """Map a free-form LLM answer to one of the allowed labels."""
    text = _to_text(raw).strip().strip("*.\"' ").lower()
    # check longer labels first so "Severe Storm" wins over "Storm"
    for label in sorted(allowed, key=len, reverse=True):
        if label.lower() in text:
            return label
    return default


def get_weather_data(state: WeatherState) -> Dict:
    """
    Fetch weather data from OpenWeatherMap API
    """
    BASE_URL = "http://api.openweathermap.org/data/2.5/weather"
    API_KEY = os.getenv("API_KEY")

    try:
        response = requests.get(
            BASE_URL,
            params={"appid": API_KEY, "q": state["city"]},
            timeout=15,
        )
        response.raise_for_status()

        data = response.json()
        weather_data = {
            "weather": data.get("weather", [{}])[0].get("description", "N/A"),
            "wind_speed": data.get("wind", {}).get("speed", "N/A"),
            "cloud_cover": data.get("clouds", {}).get("all", "N/A"),
            "sea_level": data.get("main", {}).get("sea_level", "N/A"),
            "temperature": round(data.get("main", {}).get("temp", 273.15) - 273.15, 1),
            "humidity": data.get("main", {}).get("humidity", "N/A"),
            "pressure": data.get("main", {}).get("pressure", "N/A"),
        }

        return {
            **state,
            "weather_data": weather_data,
            "messages": state["messages"] + [SystemMessage(content=f"Weather data fetched successfully for {state['city']}")],
        }

    except Exception as e:
        error_data = {
            "weather": "N/A",
            "wind_speed": "N/A",
            "cloud_cover": "N/A",
            "sea_level": "N/A",
            "temperature": "N/A",
            "humidity": "N/A",
            "pressure": "N/A",
        }
        return {
            **state,
            "weather_data": error_data,
            "messages": state["messages"] + [SystemMessage(content=f"Failed to fetch weather data for {state['city']}: {str(e)}")],
        }


def analyze_disaster_type(state: WeatherState) -> WeatherState:
    """
    Analyze weather data to identify potential disaster
    """
    weather_data = state["weather_data"]
    prompt = ChatPromptTemplate.from_template(
        """
        Based on the following weather conditions, identify if there's a potential weather disaster.
        Weather conditions:
            - Description: {weather}
            - Wind Speed: {wind_speed} m/s
            - Temperature: {temperature} °C
            - Humidity: {humidity}%
            - Pressure: {pressure} hPa

        Respond with ONLY one of these exact labels and nothing else:
        Hurricane, Flood, Heatwave, Severe Storm, Winter Storm, No Immediate Threat
        """
    )

    try:
        chain = prompt | llm | StrOutputParser()
        raw = chain.invoke(weather_data)
        disaster_type = _normalize_label(raw, DISASTER_TYPES, "No Immediate Threat")
        return {
            **state,
            "disaster_type": disaster_type,
            "messages": state["messages"] + [SystemMessage(content=f"Disaster type identified: {disaster_type}")],
        }
    except Exception as e:
        return {
            **state,
            "disaster_type": "Analysis Failed",
            "messages": state["messages"] + [SystemMessage(content=f"Failed to analyze disaster type: {str(e)}")],
        }


def assess_severity(state: WeatherState) -> WeatherState:
    """
    Assess the severity of the identified weather situation
    """
    weather_data = state["weather_data"]
    prompt = ChatPromptTemplate.from_template(
        """
        Given the weather conditions and identified disaster type: '{disaster_type}', assess the severity level.
        Consider:
            - Weather: {weather}
            - Wind Speed: {wind_speed} m/s
            - Temperature: {temperature} °C

        Respond with ONLY one word: Critical, High, Medium, or Low. No explanation.
        """
    )

    try:
        chain = prompt | llm | StrOutputParser()
        raw = chain.invoke({**weather_data, "disaster_type": state["disaster_type"]})
        severity = _normalize_label(raw, SEVERITY_LEVELS, "Low")
        return {
            **state,
            "severity": severity,
            "messages": state["messages"] + [SystemMessage(content=f"Severity assessed as: {severity}")],
        }
    except Exception as e:
        return {
            **state,
            "severity": "Assessment Failed",
            "messages": state["messages"] + [SystemMessage(content=f"Failed to assess severity: {str(e)}")],
        }


def _generate_plan(state: WeatherState, template: str, label: str) -> WeatherState:
    """Shared helper for the three response-plan nodes."""
    prompt = ChatPromptTemplate.from_template(template)
    try:
        chain = prompt | llm | StrOutputParser()
        response = chain.invoke({
            "disaster_type": state["disaster_type"],
            "severity": state["severity"],
            "city": state["city"],
        })
        return {
            **state,
            "response": response,
            "messages": state["messages"] + [SystemMessage(content=f"{label} response plan generated")],
        }
    except Exception as e:
        return {
            **state,
            "response": "Failed to generate response plan",
            "messages": state["messages"] + [SystemMessage(content=f"Failed to generate {label.lower()} response: {str(e)}")],
        }


def emergency_response(state: WeatherState) -> WeatherState:
    """
    Generate emergency response plan
    """
    return _generate_plan(
        state,
        "Create an emergency response plan for a {disaster_type} situation with {severity} severity level in {city}. "
        "Include immediate actions needed.",
        "Emergency",
    )


def civil_defense_response(state: WeatherState) -> WeatherState:
    """
    Generate civil defense response plan
    """
    return _generate_plan(
        state,
        "Create a civil defense response plan for a {disaster_type} situation with {severity} severity level in {city}. "
        "Focus on public safety measures.",
        "Civil defense",
    )


def public_works_response(state: WeatherState) -> WeatherState:
    """
    Generate public works response plan
    """
    return _generate_plan(
        state,
        "Create a public works response plan for a {disaster_type} situation with {severity} severity level in {city}. "
        "Focus on infrastructure protection.",
        "Public works",
    )


def data_logging(state: WeatherState) -> WeatherState:
    """Log weather data, disaster analysis, and response to a file."""
    log_data = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "city": state["city"],
        "weather_data": state["weather_data"],
        "disaster_type": _to_text(state["disaster_type"]),
        "severity": _to_text(state["severity"]),
        "response": _to_text(state["response"]),
    }

    try:
        with open("disaster_log.txt", "a", encoding="utf-8") as log_file:
            log_file.write(json.dumps(log_data, ensure_ascii=False) + "\n")

        return {
            **state,
            "messages": state["messages"] + [SystemMessage(content="Data logged successfully")],
        }
    except Exception as e:
        return {
            **state,
            "messages": state["messages"] + [SystemMessage(content=f"Failed to log data: {str(e)}")],
        }


def get_human_verification(state: WeatherState) -> WeatherState:
    """
    Get human verification for low/medium severity alerts
    """
    severity = _to_text(state["severity"]).strip().lower()

    if severity in ["low", "medium"]:
        print("\n" + "=" * 50)
        print(f"Low/Medium severity alert for {state['city']} requires human approval:")
        print(f"Disaster Type: {state['disaster_type']}")
        print(f"Current Weather: {state['weather_data']['weather']}")
        print(f"Temperature: {state['weather_data']['temperature']}°C")
        print(f"Wind Speed: {state['weather_data']['wind_speed']} m/s")
        print(f"Severity: {state['severity']}")
        print(f"Response Plan: {state['response']}")
        print("\nType 'y' to approve sending alert or 'n' to reject (waiting for input):")
        print("=" * 50)

        approved = False
        while True:
            try:
                user_input = input().lower().strip()
                if user_input in ["y", "n"]:
                    approved = user_input == "y"
                    print(f"Human verification result: {'Approved' if approved else 'Rejected'}")
                    break
                else:
                    print("Please enter 'y' for yes or 'n' for no:")
            except EOFError:
                # no terminal attached (e.g. running in background) -> reject safely
                print("No input available, rejecting by default.")
                approved = False
                break
            except Exception as e:
                print(f"Error reading input: {str(e)}")
                print("Please try again with 'y' or 'n':")

        return {
            **state,
            "human_approved": approved,
            "messages": state["messages"] + [
                SystemMessage(content=f"Human verification: {'Approved' if approved else 'Rejected'}")
            ],
        }
    else:
        # Auto-approve for high/critical severity
        return {
            **state,
            "human_approved": True,
            "messages": state["messages"] + [
                SystemMessage(content=f"Auto-approved {severity} severity alert")
            ],
        }


def format_weather_email(state: WeatherState) -> str:
    """Format weather data and severity assessment into an email message"""
    weather_data = state["weather_data"]
    severity = _to_text(state["severity"])

    email_content = f"""
    Weather Alert for {state['city']}

    Disaster Type: {_to_text(state['disaster_type'])}
    Severity Level: {severity}

    Current Weather Conditions:
    - Weather Description: {weather_data['weather']}
    - Temperature: {weather_data['temperature']}C
    - Wind Speed: {weather_data['wind_speed']} m/s
    - Humidity: {weather_data['humidity']}%
    - Pressure: {weather_data['pressure']} hPa
    - Cloud Cover: {weather_data['cloud_cover']}%

    Response Plan:
    {_to_text(state['response'])}

    This is an automated weather alert generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    """

    if severity.strip().lower() in ["low", "medium"]:
        email_content += "\nNote: This low/medium severity alert has been verified by a human operator."

    return email_content


def send_email_alert(state: WeatherState) -> WeatherState:
    """
    Send weather alert email
    """
    sender_email = os.getenv("SENDER_EMAIL")
    receiver_email = os.getenv("RECEIVER_EMAIL")
    password = os.getenv("EMAIL_PASSWORD")

    if not (sender_email and receiver_email and password):
        return {
            **state,
            "messages": state["messages"] + [
                SystemMessage(content="Failed to send email alert: SENDER_EMAIL / RECEIVER_EMAIL / EMAIL_PASSWORD missing in .env")
            ],
        }

    severity_text = _to_text(state["severity"])

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg["Subject"] = f"Weather Alert: {severity_text} severity weather event in {state['city']}"

    body = format_weather_email(state)
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()

        severity = severity_text.strip().lower()
        if severity in ["low", "medium"]:
            print(f"\nVerification was approved by human, Email sent to {receiver_email} successfully")
        else:
            print("\nEmail sent successfully for high severity alert")

        return {
            **state,
            "messages": state["messages"] + [SystemMessage(content=f"Successfully sent weather alert email for {state['city']}")],
            "alerts": state.get("alerts", []) + [f"Email alert sent: {datetime.now()}"],
        }

    except Exception as e:
        print(f"\nFailed to send email: {e}")
        return {
            **state,
            "messages": state["messages"] + [SystemMessage(content=f"Failed to send email alert: {str(e)}")],
        }


def route_response(state: WeatherState) -> Literal["emergency_response", "civil_defense_response", "public_works_response"]:
    """Route to appropriate department based on disaster type and severity"""
    disaster = _to_text(state["disaster_type"]).strip().lower()
    severity = _to_text(state["severity"]).strip().lower()

    if severity in ["critical", "high"]:
        return "emergency_response"
    elif "flood" in disaster or "storm" in disaster:
        return "public_works_response"
    else:
        return "civil_defense_response"


def handle_no_approval(state: WeatherState) -> WeatherState:
    """
    Handle cases where human verification was rejected
    """
    print("\nVerification was not approved by human, Email not sent")

    message = (
        f"Alert not sent for {state['city']} - "
        f"Weather severity level '{_to_text(state['severity'])}' was deemed non-critical "
        f"by human operator and verification was rejected."
    )
    return {
        **state,
        "messages": state["messages"] + [SystemMessage(content=message)],
    }


def verify_approval_router(state: WeatherState) -> Literal["send_email_alert", "handle_no_approval"]:
    """Route based on human approval decision"""
    return "send_email_alert" if state.get("human_approved") else "handle_no_approval"