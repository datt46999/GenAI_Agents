from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


from langgraph.graph import StateGraph, END, START

from config import ConversationState, Config
from planning import PlannerAgent
from inference import InferenceAgent
from discovery import DiscoveryAgent


def classify_user_input(state: ConversationState)-> ConversationState:
    """
    Classfies user input to detemine if it require database access.
    """

    system_prompt = """You are an input classifier. Classify the user's input into one of these categories:
    - DATABASE_QUERY: Question about data, requiring database access.
    - GREETING: Generate greeting, how are you etc.
    - CHICHAT: Generate conversation not requiring  database.
    - FAREWELL: Goodbye message

    Respond with ONLY the category name.
    """

    messages = [
        ('system', system_prompt),
        ('user', state['question'])
    ]

    llm = ChatOpenAI(temperature =0, model = "gpt-5.6-terra")

    response = llm.invoke(messages)
    classification = response.content.strip()

    return {
        **state,
        "input_type": classification
    }

class SupervisorAgent:

    """
    Over see the coordination of the other agents to respond to the request from the user.
    Classifier the request and decides if it can simple respond of if it need to do something different.
    If the request to database related, it triggers a database discovery process which build relationship of graph of the table and field.
    """
    def __init__(self):
        """
        Initialize configuration and agent
        """

        self.config = Config()
        self.inference_agent = InferenceAgent()
        self.planner_agent = PlannerAgent()
        self.discovery_agent = DiscoveryAgent()

        self.db_response_prompt = ChatPromptTemplate.from_template([
            ("system", """You are a response coordinator that create final responses based on:
            Original Question: {question}
            Database Results: {db_results}

            Rules:
            1. ALWAY include ALL results from database queries in your response.
            2. Format the response clearly with each piece of information on it own line.
            3. Use pullet point or numbers for multiple  pieces of information.
            """)
        ])


        self.chat_response_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a friendly AI assistant.
            Respond naturally to the user's message.
            Keep responses brief and friendly.
            Don't make up information about weather, traffic, or other external data.
            """)
        ])

    def create_plan(self, state: ConversationState)-> ConversationState:
        """
        generate plan using Planner Agent
        """
        plan = self.planner_agent.create_plan( question = state['question'])
        inference_steps = [step for step in plan if step.startswith('Inference:')]
        General_steps = [step for step in plan if step.startswith('General')]


        # if inference_steps:
        #     logger.info("Inference Steps:")
        #     for i, step in enumerate(inference_steps, 1):
        #         logger.info(f"  {i}. {step}")
        # if general_steps:
        #     logger.info("General Steps:")
        #     for i, step in enumerate(general_steps, 1):
        #         logger.info(f"  {i}. {step}")

        return {
            **state,
            "plan": plan
        }
    def execute_plan(self, state: ConversationState) -> ConversationState:
        """
        execute the generated plan step by step
        """

        results =[]
        try: 

            for step in state['plan']:  
                if ':' not in step:
                    continue

                step_type, content = step.split(':', 1)
                content = content.strip()

                if step_type.lower().strip() == 'inference':
                    # Handle inference steps using the InferenceAgent
                    try:
                        result = self.inference_agent.query(content, state.get('db_graph'))
                        results.append(f"Step: {step}\nResult: {result}")
                    except Exception as e:
                        # logger.error(f"Error in inference step: {str(e)}", exc_info=True)
                        results.append(f"Step: {step}\nError: Query failed - {str(e)}")
                else:
                    # Handle general steps
                    results.append(f"Step: {step}\nResult: {content}")

            # Return state with results
            return {
                **state,
                "db_results": "\n\n".join(results) if results else "No results were generated."
            }
        except Exception as e:
            # logger.error(f"Error in execute_plan: {str(e)}", exc_info=True)
            return {**state, "db_results": f"Error executing steps: {str(e)}"}
    def generate_response(self, state: ConversationState) -> ConversationState:
        """
        Generate final response
        """

        is_chat = state.get("input_type") in ["GREETING", "CHITCHAT", "FAREWELL"]
        prompt = self.chat_response_prompt if is_chat else self.db_response_prompt

        # Invoke the LLM to generate the response
        response = self.config.llm.invoke(prompt.format(
            question=state['question'],
            db_results=state.get('db_results', '')
        ))

        # Update state with the response and clear the plan
        return {**state, "response": response.content, "plan": []}



def discover_database(state: ConversationState) -> ConversationState:
    """
    Check if the database graph is already present in the state"""


    if state.get('db_graph') is None:
      
        
        # Use the DiscoveryAgent to generate the database graph
        discovery_agent = DiscoveryAgent()
        graph = discovery_agent.discover()
        

        
        # Update the state with the discovered database graph
        return {**state, "db_graph": graph}
    
    # Return the existing state if the database graph already exists
    return state


def create_graph():
    supervisor = SupervisorAgent()
    builder = StateGraph(ConversationState)


    builder.add_node("classify_input", classify_user_input) 
    builder.add_node("discover_database", discover_database) 
    builder.add_node("create_plan", supervisor.create_plan)  
    builder.add_node("execute_plan", supervisor.execute_plan) 
    builder.add_node("generate_response", supervisor.generate_response)  


    builder.add_edge(START, "classify_input")
    builder.add_conditional_edges(
        'classify_input',
        lambda x: 'discover_database' if x.get('input_type') =="DATABASE_QUERY" else "genrerate_response"
    )

    builder.add_edge("discover_database", "create_plan")

    builder.add_conditional_edges(
        "create_plan",
        lambda x: "execute_plan" if x.get("plan") is not None else "generate_response"
    )

    builder.add_edge("execute_plan", "generate_response")

    # End the process after generating the response
    builder.add_edge("generate_response", END)

    # Compile and return the state graph
    return builder.compile()


if __name__ == "__main__":
    graph = create_graph()

    state = graph.invoke({
        "question": "Hi there, how goes it?"
    })
    print(f"State after first invoke: {state}")
    print(f"Response 1: {state['response']}\n")



    state = graph.invoke({
        **state,
        "question": "Who are the top 3 artists by number of tracks?"
    })
    print(f"State after second invoke: {state}")
    print(f"Response 2: {state['response']}\n")