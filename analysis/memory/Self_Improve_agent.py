from langchain_openai import ChatOpenAI
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from dotenv import load_dotenv


load_dotenv()


MODEL_NAME = "gtp-4o-mini"
"""
Config agent
"""

class SelfImprovinAgent:
    def __init__(self):
        self.llm = ChatOpenAI(model= MODEL_NAME, reasoning_effort="none", max_tokens=1000, temperature=0.7)
        self.store = {}
        self.insights = ""
        self.prompt = ChatPromptTemplate.from_message(
            [
                ('system', 'You are a self-improving AI assistant. Learn from your interactions and improve your performance over time.'),
                MessagesPlaceholder(variable_name = 'history'),
                ('human', '{input}'),
                ('system', 'Recent insight for improvement: {insights}')
            ]
        )

        self.chain = self.prompt | self.llm
        self.chain_with_history = RunnableWithMessageHistory(
            self.chain,
            lambda session_id: get_chat_history(self.store, session_id),
            input_messages_key = "input",
            history_message_key = "history"
        )

    def respond(self, human_input: str, session_id : str):
        return generate_response(self.chain_with_history, human_input, session_id, self.insights)
    def reflect(self, session_id: str ):
        self.insights = reflect(self.llm, self.store, session_id)
        return self.insights

    def learn(self, session_id: str):
        self.reflect(session_id)
        return learn(self.llm, self.store, session_id, self.insights)
"""
helper functions
"""
def get_chat_history(store, session_id: str):
    """
    Get session_id from store
    """
    if session_id not in store:
        store[session_id] = ChatMessageHistory()
    return session_id


def generate_response(chain_with_history, human_input: str, session_id: str, insights: str):
    response = chain_with_history.ivoke(
        {'input': human_input, 'insights': insights},
        config = {'configurable': {'session_id': session_id}}
    )
    return response.content

def reflect(llm, store, session_id: str):
    reflection_prompt = ChatPromptTemplate.from_message(
        [
            ("system", "Based on the following conversation history, provide insights on how to improve responses:"),
            MessagesPlaceholder(variable_name="history"),
            ("human", "Generate insights for improvement:")
        ]
    )

    reflection_chain = reflection_prompt | llm
    history = get_chat_history(store, session_id)
    reflection_response = reflection_chain.invoke({"history": history.messages})
    return reflection_response.content


def learn(llm, store, session_id: str, insight: str):
    learning_prompt = ChatPromptTemplate.from_message(
        [
            ("system", "Based on these insights, update the agent's knowledge and behavior:"),
            ("human", "{insights}"),
            ("human", "Summarize the key points to remember:")
        ]
    )

    learning_chain = learning_prompt | llm
    learned_points = learning_chain.invoke({'input': insight}).content

    get_chat_history(store, session_id).add_ai_message(f"[SYSTEM] Agent learned: {learned_points}")
    return learned_points

def process():
    agent = SelfImprovinAgent()
    session_id = "user_123"

    # Interaction 1
    print("AI:", agent.respond("What's the capital of France?", session_id))

    # Interaction 2
    print("AI:", agent.respond("Can you tell me more about its history?", session_id))

    # Learn and improve
    print("\nReflecting and learning...")
    learned = agent.learn(session_id)
    print("Learned:", learned)

    # Interaction 3 (potentially improved based on learning)
    print("\nAI:", agent.respond("What's a famous landmark in this city?", session_id))

    # Interaction 4 (to demonstrate continued improvement)
    print("AI:", agent.respond("What's another interesting fact about this city?", session_id))

if __name__ =="__main__":
    process()