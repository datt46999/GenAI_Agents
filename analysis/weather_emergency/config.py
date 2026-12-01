from typing import TypedDict, List, Dict, Union

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage


llm = ChatGoogleGenerativeAI(model ="gemini-flash-latest")
class WeatherState(TypedDict):
    messages: List[Union[SystemMessage, HumanMessage, AIMessage]]
    weather_data: Dict
    disaster_type: str
    severity: str
    response: str

    city: str   
    alerts: List[str]
    human_approved: bool


