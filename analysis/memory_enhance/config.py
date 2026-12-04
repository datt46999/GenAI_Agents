from typing import TypedDict, Annotated, Literal

from langgraph.graph import add_messages
from langchain.chat_models import init_chat_model
from langgraph.store.memory import InMemoryStore 


from pydantic import BaseModel, Field

MODEL = "gpt-6-luna"  # OpenAI's listed successor to gpt-4o-mini, which it retires on 2027-01-14
llm = init_chat_model(f"openai:{MODEL}", reasoning_effort="none", use_responses_api=False)
store = InMemoryStore(index={"embed": "openai:text-embedding-3-small"})

class State(TypedDict):
    email_input: dict  
    messages: Annotated[list, add_messages]  
    triage_result: str 


class Router(BaseModel):
    reasoning : str = Field(desciption = "Step-by-Step reasoning behind the classification")
    classification :Literal["ignore", "respond", "notify"] = Field(
        description="The classification of an email: 'ignore', 'notify', or 'respond'."
    )