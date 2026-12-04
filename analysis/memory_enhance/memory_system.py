from langchain_core.prompts import PromptTemplate
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool

from langgraph.store.memory import InMemoryStore 
from langgraph.prebuilt import create_react_agent
from langgraph.graph import StateGraph, START, END


from langmem import create_manage_memory_tool, create_search_memory_tool
from langmem import create_multi_prompt_optimizer


from config import *





"""
=================================================================
Episodic memory
=================================================================
"""

llm_router = llm.with_structured_output(Router)


def format_few_shot_examples(examples):
    formatted_examples =[]
    for eg in examples:
        email = eg.value['email']
        label = eg.value['lable']
        formatted_examples.append(
            f"From: {email['author']}\nSubject: {email['subject']}\nBody: {email['email_thread'][:300]}...\n\nClassification: {label}"
        )
    return "\n\n".join(formatted_examples)


def triage_email(state: State, config: dict, store : InMemoryStore)->dict:
    email = state["email_input"]
    user_id = config["configurable"]["langgraph_user_id"]
    name_space =("email_assistant", user_id, "examples") 


    examples = store.search(name_space, query =str(email))
    formatted_examples = format_few_shot_examples(examples)

    prompt_template = PromptTemplate.from_template("""You are an email triage assistant. Classify the following email:
        From: {author}
        To: {to}
        Subject: {subject}
        Body: {email_thread}

        Classify as 'ignore', 'notify', or 'respond'.

        Here are some examples of previous classifications:
        {examples}
        """)
    prompt = prompt_template.format(examples=formatted_examples, **email)
    messages = [HumanMessage(content=prompt)]
    result = llm_router.invoke(messages)
    if result.classification == "respond":
        # Hand the email to the response agent, which only sees `messages`
        return {
            "triage_result": result.classification,
            "messages": [HumanMessage(content=f"Respond to the email {email}")],
        }
    return {"triage_result": result.classification}


"""
========================================================================
define tool with semantic memory
========================================================================
"""

@tool
def write_email(to: str, subject: str, content: str) -> str:
    """Write and send an email."""
    print(f"Sending email to {to} with subject '{subject}'\nContent:\n{content}\n")
    return f"Email sent to {to} with subject '{subject}'"

@tool
def check_calendar_availability(day: str) -> str:
    """Check calendar availability for a given day."""
    return f"Available times on {day}: 9:00 AM, 2:00 PM, 4:00 PM"

# Create LangMem memory tools (using the configured user ID
manage_memory_tool = create_manage_memory_tool(namespace=("email_assistant", "{langgraph_user_id}", "collection"))
search_memory_tool = create_search_memory_tool(namespace=("email_assistant", "{langgraph_user_id}", "collection"))

tools = [write_email, check_calendar_availability, manage_memory_tool, search_memory_tool]


def create_agent_prompt(state, config, store):
    messages = state['messages']
    user_id = config["configurable"]["langgraph_user_id"]
    
    # Get the current response prompt from procedural memory
    system_prompt = store.get(("email_assistant", user_id, "prompts"), "response_prompt").value["prompt"]
    
    return [{"role": "system", "content": system_prompt}] + messages

response_agent = create_react_agent(
    tools=tools,
    prompt=create_agent_prompt,
    store=store,
    model=llm  # Using 'model' instead of 'llm'
)

def sub_graph():
    workflow = StateGraph(State)

    # Update this line to pass the store to the node
    workflow.add_node("triage", lambda state, config: triage_email(state, config, store))
    workflow.add_node("response_agent", response_agent)

    def route_based_on_triage(state):
        if state["triage_result"] == "respond":
            return "response_agent"
        else:
            return END

    workflow.add_edge(START, "triage")
    workflow.add_conditional_edges("triage", route_based_on_triage,
                                {
                                    "response_agent": "response_agent",
                                    END: END
                                })

    # Compile the graph
    return workflow.compile(store=store)
"""
========================================================================
Produral Memory
========================================================================
"""

initial_triage_prompt = """You are an email triage assistant. Classify the following email:
From: {author}
To: {to}
Subject: {subject}
Body: {email_thread}

Classify as 'ignore', 'notify', or 'respond'.

Here are some examples of previous classifications:
{examples}
"""

initial_response_prompt = """You are a helpful assistant. Use the tools available, including memory tools, to assist the user."""

store.put(("email_assistant", "test_user", "prompts"), "triage_prompt", {"prompt": initial_triage_prompt})  
store.put(("email_assistant", "test_user", "prompts"), "response_prompt", {"prompt": initial_response_prompt})

def triage_email_with_procedural_momory(state: State, config: dict, store: InMemoryStore)->dict:
    email = state["email_input"]
    user_id = config["configurable"]["langgraph_user_id"]

    # Retrieve the current triage prompt (procedural memory)
    current_prompt_template = store.get(("email_assistant", user_id, "prompts"), "triage_prompt").value["prompt"]

    # Retrieve relevant examples from memory (episodic memory)
    namespace = ("email_assistant", user_id, "examples")
    examples = store.search(namespace, query=str(email))
    formatted_examples = format_few_shot_examples(examples)


    # Format the prompt
    prompt = PromptTemplate.from_template(current_prompt_template).format(examples=formatted_examples, **email)
    messages = [HumanMessage(content=prompt)]
    result = llm_router.invoke(messages)
    if result.classification == "respond":
        # Hand the email to the response agent, which only sees `messages`
        return {
            "triage_result": result.classification,
            "messages": [HumanMessage(content=f"Respond to the email {email}")],
        }
    return {"triage_result": result.classification}



def optimize_prompts(feedback: str, config: dict, store: InMemoryStore):
    """
    Improve our prompt base on feedback
    """

    user_id = config["configurable"]["langgraph_user_id"]

    # get current prompt
    triage_prompt = store.get(("email_assistant", user_id, "prompts"), "triage_prompt").value["prompt"]
    response_prompt = store.get(("email_assistant", user_id, "prompts"), "response_prompt").value["prompt"]


    # Create a more relevant test example based on our actual email
    sample_email = {
        "author": "Alice Smith <alice.smith@company.com>",
        "to": "John Doe <john.doe@company.com>",
        "subject": "Quick question about API documentation",
        "email_thread": "Hi John, I was reviewing the API documentation and noticed a few endpoints are missing. Could you help? Thanks, Alice",
    }
    
    # Create the optimizer
    optimizer = create_multi_prompt_optimizer(llm)
    
    # Create a more relevant conversation trajectory with feedback
    conversation = [
        {"role": "system", "content": response_prompt},
        {"role": "user", "content": f"I received this email: {sample_email}"},
        {"role": "assistant", "content": "How can I assist you today?"}
    ]
    
    # Format prompts
    prompts = [
        {"name": "triage", "prompt": triage_prompt},
        {"name": "response", "prompt": response_prompt}
    ]

    try:
        # More relevant trajectories 
        trajectories = [(conversation, {"feedback": feedback})]
        result = optimizer.invoke({"trajectories": trajectories, "prompts": prompts})
        
        # Extract the improved prompts
        improved_triage_prompt = next(p["prompt"] for p in result if p["name"] == "triage")
        improved_response_prompt = next(p["prompt"] for p in result if p["name"] == "response")
        
    except Exception as e:
        print(f"API error: {e}")
        print("Using manual prompt improvement as fallback")
        
        # More specific manual improvements
        improved_triage_prompt = triage_prompt + "\n\nNote: Emails about API documentation or missing endpoints are high priority and should ALWAYS be classified as 'respond'."
        improved_response_prompt = response_prompt + "\n\nWhen responding to emails about documentation or API issues, acknowledge the specific issue mentioned and offer specific assistance rather than generic responses."
    
    # Store the improved prompts
    store.put(("email_assistant", user_id, "prompts"), "triage_prompt", {"prompt": improved_triage_prompt})
    store.put(("email_assistant", user_id, "prompts"), "response_prompt", {"prompt": improved_response_prompt})
    
    print(f"Triage prompt improved: {improved_triage_prompt[:100]}...")
    print(f"Response prompt improved: {improved_response_prompt[:100]}...")
    
    return "Prompts improved based on feedback!"