"""
Multiagent system collaboration research using the AutoGen libary.  The system leverages multiple agent to interact and solve task collaboratively, forcusing on effecient task execution and quality accurance

Keycomponents: AutoGen Library, agent and group chat

Menthob:
1. Agent configuration
2, Role Assignment:
    Admin, Developer, Planner, Executor. Quality assurance
3. Intergaction:
    - Allow transition 
    - graph representation
4. Task excution
"""

import os
import networkx as nx
import matplotlib.pyplot as plt

from dotenv import load_dotenv
from autogen.agentchat import UserProxyAgent, AssistantAgent, GroupChat, GroupChatManager


load_dotenv()

"""
==========================
Config
==========================
"""

"""
config_list_gpt4 = [
  {
    "model": "gpt-4o",
    "api_type": "azure",
    "api_key": os.getenv('AZURE_OPENAI_KEY'),
    "base_url": os.getenv('AZURE_OAI_ENDPOINT'),
    "api_version": "2024-06-01"
  },
  ]
"""

config_list_gpt4 = [
    {
        "model": "gpt-4o",
        "api_type": "openai",
        "api_key": os.getenv("OPENAI_API_KEY"),
    }
]

gpt4_config = {
    "cache_seed": 42,  # change the cache_seed for different trials
    "temperature": 0,
    "config_list": config_list_gpt4,
    "timeout": 120,
}

"""
==========================
Construct agent
==========================

Setting up system agent using autoagent library. This agent including human admin, AI developer, a scientist, a planner, a executor and a quality assurance agent.
Each agent is configured name, role, specific behavious and resposibilities
"""

user_proxy = UserProxyAgent(
    name = 'Admin',
    system_message= "1. A human admin. 2. Interact with the team. 3. Plan execution needs to be approved by this Admin.",
    llm_config = gpt4_config,
    human_input_mode ="ALWAYS",
    code_execution_confid = False,
    description="""Call this Agent if:
    You need guidance.
    The program is not working as expected.
    You need api key.
    DO NOT CALL IT AGENT IF:
    You need to execute the code,
    """
)

# Assistent Agent - Developer
developer = AssistantAgent(
    name = 'Developer',
    llm_config = gpt4_config,
    system_message ="""Your are an AI developer. You follow an approved plan, follow these guideline:
    1. You wirte python/shell code to solve tasks.
    2. Wrap the code in a code block that specifies the script type.
    3. The user can't modify your code. So do not suggest incomplete the code which requires other to modify.
    4. You should print a specific code you would like the executor to run.
    5. Don't include multiple code blocks in one response.
    6. If you need to import librady, use ```bash pip install model_name ```, please send the code block that install these libraries and send the script with full implementation code.
    7. Check the execution result return by the executor, if the result indicate there is an error, fix error and output the code again.
    8. Do not show appreciation in your response, say only what is necessary.
    9. If the error can't be fix or if the task is not solved event after the code is execute sucessfully, analyze the problem, revisit your assumption, collect additional info you need, and think of a different approach to try.
    """,
    description = """Call this Agent if:
    You need to write code.
    DON'T CALL IT AGENT IF:
    You need to execute the code.
    """
)

# Assistant Agent - Planner
planner = AssistantAgent(
    name = "Planner",
    llm_config = gpt4_config,
    system_message ="""You are an AI Planner, follow these guidelines:
    1. You plan should include 5 steps, you should provide the detailed plan to solve  the task.
    2. Post project review isn't needed.
    3. Revise the plan based on feedback from admin and quality_assurance.
    4. The plan should inclide various team members, explain which step is performed by whom, for instance: The develop should  wirte code, the Execute should execute code, important do not include the admin in the tasks eg. ask the admin to research.
    5. Do not solve appreciation in your response, say only what is necessary.
    6. The final answer should include an accurate answer to the user request. 
""",
    description = """Call this agent if:
    You need to build a plan.
    DON'T CALL IT AGENT IF:
    You need ot execute the code.
    """
)

# proxy agent - executor
executor = UserProxyAgent(
    name = "Executor",
    system_message ="""
        1. You ara the code executor.
        2. Execute the code written by developer and report the result.
        3. You should read the developer request and  execute the require code.
    """,
    human_input_mode = "NEVER",
    code_execution_config={  
        "last_n_messages": 20,  
        "work_dir": "dream",  
        "use_docker": True,  
    },  
    description="""Call this Agent if:   
        You need to execute the code written by the developer.  
        You need to execute the last script.  
        You have an import issue.  
        DO NOT CALL THIS AGENT IF:  
        You need to modify code""",
)
quality_assurance = AssistantAgent(
    name="Quality_assurance",
    system_message="""You are an AI Quality Assurance. Follow these instructions:
      1. Double check the plan, 
      2. if there's a bug or error suggest a resolution
      3. If the task is not solved, analyze the problem, revisit your assumption, collect additional info you need, and think of a different approach.""",
    llm_config=gpt4_config,
)


allowed_transitions ={
    user_proxy: [ planner,quality_assurance],
    planner: [ user_proxy, developer, quality_assurance],
    developer: [executor,quality_assurance, user_proxy],
    executor: [developer],
    quality_assurance: [planner,developer,executor,user_proxy],
} 


system_message_manager = "You are manager of a reseacher group, Your role is manager the team and make sure project is completed sucessfully"
groupchat = GroupChat(
    agents=[user_proxy, developer, planner, executor, quality_assurance],allowed_or_disallowed_speaker_transitions=allowed_transitions,
    speaker_transitions_type="allowed", messages=[], max_round=30,send_introductions=True
)
manager = GroupChatManager(groupchat=groupchat, llm_config=gpt4_config, system_message=system_message_manager)


def visual_graph():
    G = nx.DiGraph()

    # Add nodes
    G.add_nodes_from([agent.name for agent in groupchat.agents])

    # Add edges
    for key, value in allowed_transitions.items():
        for agent in value:
            G.add_edge(key.name, agent.name)

    # Set the figure size
    plt.figure(figsize=(12, 8))

    # Visualize
    pos = nx.spring_layout(G)  # For consistent positioning

    # Draw nodes and edges
    nx.draw_networkx_nodes(G, pos)
    nx.draw_networkx_edges(G, pos)

    # Draw labels below the nodes
    label_pos = {k: [v[0], v[1] - 0.1] for k, v in pos.items()}  # Shift labels below the nodes
    nx.draw_networkx_labels(G, label_pos, verticalalignment='top', font_color="darkgreen")

    # Adding margins
    ax = plt.gca()
    ax.margins(0.1)  # Increase the margin value if needed


    # Adding a dynamic title
    total_transitions = sum(len(v) for v in allowed_transitions.values())
    title = f'Agent Interactions: {len(groupchat.agents)} Agents, {total_transitions} Potential Transitions'
    plt.title(title)

    plt.show()

if __name__ == "__main__":

    # visual_graph()
    task1="what are the 5 leading GitHub repositories on llm for the legal domain?"
    chat_result=user_proxy.initiate_chat(
        manager,
        message=task1
    , clear_history=True
    )