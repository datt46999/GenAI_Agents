from collections import deque
from typing import Deque, Dict

from dotenv import load_dotenv
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_openai import ChatOpenAI

load_dotenv()

# ================= Config =================
MODEL_NAME = "gpt-4o-mini"
MIN_MEMORY_LENGTH = 20   # only remember user inputs longer than this
MAX_MEMORIES = 5         # keep the N most recent memories per session

llm = ChatOpenAI(model=MODEL_NAME, temperature=0, max_tokens=1000)

# ================= Memory stores =================
chat_store: Dict[str, ChatMessageHistory] = {}
long_term_memory: Dict[str, Deque[str]] = {}


def get_chat_history(session_id: str) -> BaseChatMessageHistory:
    """Get (or create) the short-term chat history for a session."""
    if session_id not in chat_store:
        chat_store[session_id] = ChatMessageHistory()
    return chat_store[session_id]


def update_long_term_memory(session_id: str, user_input: str) -> None:
    """Store notable user inputs; oldest entries drop off automatically."""
    memories = long_term_memory.setdefault(session_id, deque(maxlen=MAX_MEMORIES))
    if len(user_input) > MIN_MEMORY_LENGTH:
        memories.append(f"User said: {user_input}")


def get_long_term_memory(session_id: str) -> str:
    """Return long-term memories for a session as one string."""
    memories = long_term_memory.get(session_id)
    return "\n".join(memories) if memories else "(none)"


# ================= Chain =================
prompt = ChatPromptTemplate.from_messages([
    ("system",
     "You are a helpful AI assistant. Use the long-term memory below if relevant.\n"
     "Long-term memory:\n{long_term_memory}"),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}"),
])

chain_with_history = RunnableWithMessageHistory(
    prompt | llm,
    get_chat_history,
    input_messages_key="input",
    history_messages_key="history",
)


def chat(user_input: str, session_id: str) -> str:
    """Send one message and return the assistant's reply."""
    response = chain_with_history.invoke(
        {"input": user_input, "long_term_memory": get_long_term_memory(session_id)},
        config={"configurable": {"session_id": session_id}},
    )
    update_long_term_memory(session_id, user_input)
    return response.content


# ================= Demo =================
def main() -> None:
    session_id = "user_123"

    for msg in [
        "Hello! My name is Alice.",
        "What's the weather like today?",
        "I love sunny days.",
        "Do you remember my name?",
    ]:
        print(f"User: {msg}")
        print(f"AI:   {chat(msg, session_id)}\n")

    print("=" * 80)
    print("Conversation History:")
    for message in get_chat_history(session_id).messages:
        print(f"{message.type}: {message.content}")

    print("\nLong-term Memory:")
    print(get_long_term_memory(session_id))


if __name__ == "__main__":
    main()