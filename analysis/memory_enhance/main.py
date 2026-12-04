from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import create_react_agent

from config import State, llm, store
from memory_system import (
    triage_email_with_procedural_memory,
    create_agent_prompt,
    optimize_prompts,
    tools,
)

USER_ID = "test_user"
CONFIG = {"configurable": {"langgraph_user_id": USER_ID}}

EMAIL_INPUT = {
    "email_input": {
        "author": "Alice Smith <alice.smith@company.com>",
        "to": "John Doe <john.doe@company.com>",
        "subject": "Quick question about API documentation",
        "email_thread": (
            "Hi John, I was reviewing the API documentation and noticed a few "
            "endpoints are missing. Could you help? Thanks, Alice"
        ),
    }
}

API_DOC_EXAMPLE = {
    "email": {
        "author": "Developer <dev@company.com>",
        "to": "John Doe <john.doe@company.com>",
        "subject": "API Documentation Issue",
        "email_thread": "Found missing endpoints in the API docs. Need urgent update.",
    },
    "label": "respond",
}

FEEDBACK = (
    "The agent didn't properly recognize that emails about API documentation issues "
    "are high priority and require immediate attention. When an email mentions "
    "'API documentation', it should always be classified as 'respond' with a helpful tone. "
    "Also, instead of just responding with 'How can I assist you today?', the agent should "
    "acknowledge the specific documentation issue mentioned and offer assistance."
)


def route_based_on_triage(state: State) -> str:
    return "response_agent" if state["triage_result"] == "respond" else END


def create_email_agent(store):
    """Build a fresh graph so the response agent picks up the latest stored prompts."""
    response_agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=create_agent_prompt,
        store=store,
    )

    workflow = StateGraph(State)
    workflow.add_node(
        "triage",
        lambda state, config: triage_email_with_procedural_memory(state, config, store),
    )
    workflow.add_node("response_agent", response_agent)

    workflow.add_edge(START, "triage")
    workflow.add_conditional_edges(
        "triage",
        route_based_on_triage,
        {"response_agent": "response_agent", END: END},
    )
    return workflow.compile(store=store)


def run_agent(title: str) -> None:
    print(f"\n\n{title}\n\n")
    agent = create_email_agent(store)
    for output in agent.stream(EMAIL_INPUT, config=CONFIG):
        for node, value in output.items():
            print(f"-----\n{node}:\n{value}")
        print("-----")


def main() -> None:
    # 1. Baseline behaviour
    run_agent("Processing original email BEFORE optimization...")

    # 2. Episodic memory: add a labelled example
    store.put(("email_assistant", USER_ID, "examples"), "api_doc_example", API_DOC_EXAMPLE)
    print("Added API documentation example to episodic memory")

    # 3. Procedural memory: optimize prompts from feedback
    optimize_prompts(FEEDBACK, CONFIG, store)

    # 4. Same email, fresh agent with updated prompts
    run_agent("Processing the SAME email AFTER optimization with a fresh agent...")


if __name__ == "__main__":
    main()