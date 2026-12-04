import os
import networkx import nx

from typing import TypedDict, Optional, Annotated, List
from typing_extensions import NotRequired


from langchain_community.utilities import SQLDatabase
from langchain_openai import ChatOpenAI


class Config:
    """
    Load environment, Ensure all required variable, config database and load LLM
    """
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.db = os.getenv("DATABASE")

        if not all([self.openai_api_key, self.db]):
            raise ValueError("Missing require enviroment variables: OPENAI_API_KEY, DATABASE ")

        self.db_engine = SQLDatabase.from_uri(f"sqlite:///{self.db}")


        self.llm = ChatOpenAI(model_name ="gpt-5.6-terra", temperature = 0, reasoning_effort ="None")
        self.llm_gpt4 = ChatOpenAI(temperature=0, model_name="gpt-5.6-sol", reasoning_effort="none", use_responses_api=False)



"""
===========================================================
Agent state

State object to help agent track:
- the question
- the type of input from the user
- plan what was generate by planning agent
- supervisor response
- the graph dataset that was generate by the discovery

===========================================================
"""


def db_graph_reducer():
    # Reducer function for handling database graph updates
    def _reducer(previous_value: Optional[nx.Graph], new_value: nx.Graph) -> nx.Graph:
        if previous_value is None:  # If no previous graph exists, use the new graph
            return new_value
        return previous_value  # Otherwise, retain the existing graph
    return _reducer

def plan_reducer():
    # Reducer function for updating plans
    def _reducer(previous_value: Optional[List[str]], new_value: List[str]) -> List[str]:
        return new_value if new_value is not None else previous_value  # Use the new plan if available
    return _reducer

def classify_input_reducer():
    # Reducer function for input classification
    def _reducer(previous_value: Optional[str], new_value: str) -> str:
        return new_value  # Always replace with the latest classification
    return _reducer

class ConversationState(TypedDict):
    # Defines the conversation state structure and associated reducers
    question: str  # Current user question
    input_type: Annotated[str, classify_input_reducer()]  # Classification of the input type
    plan: Annotated[List[str], plan_reducer()]  # Step-by-step plan to respond to the question
    db_results: NotRequired[str]  # Optional field for database query results
    response: NotRequired[str]  # Optional field for generated response
    db_graph: Annotated[Optional[nx.Graph], db_graph_reducer()] = None  # Optional field for database graph