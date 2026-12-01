
from langgraph.graph import StateGraph, START, END

from config import *
from node_function import *
def create_graph():
    workflow = StateGraph(WeatherState)

# Add nodes
    workflow.add_node("get_weather", get_weather_data)
    workflow.add_node("social_media_monitoring", social_media_monitoring)
    workflow.add_node("analyze_disaster", analyze_disaster_type)
    workflow.add_node("assess_severity", assess_severity)
    workflow.add_node("data_logging", data_logging)
    workflow.add_node("emergency_response", emergency_response)
    workflow.add_node("civil_defense_response", civil_defense_response)
    workflow.add_node("public_works_response", public_works_response)
    workflow.add_node("get_human_verification", get_human_verification)
    workflow.add_node("send_email_alert", send_email_alert)
    workflow.add_node("handle_no_approval", handle_no_approval)

    # Add edges
    workflow.add_edge("get_weather", "social_media_monitoring")
    workflow.add_edge("social_media_monitoring", "analyze_disaster")
    workflow.add_edge("analyze_disaster", "assess_severity")
    workflow.add_edge("assess_severity", "data_logging")
    workflow.add_conditional_edges("data_logging", route_response)

    workflow.add_edge("civil_defense_response", "get_human_verification")
    workflow.add_edge("public_works_response", "get_human_verification")
    workflow.add_conditional_edges("get_human_verification", verify_approval_router)
    workflow.add_edge("emergency_response", "send_email_alert")
    workflow.add_edge("send_email_alert", END)
    workflow.add_edge("handle_no_approval", END)

    workflow.set_entry_point("get_weather")

    return workflow.compile()


