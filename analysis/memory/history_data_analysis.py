import os 

from typing import List, Dict
from dotenv import load_dotenv
from time import time 

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage


load_dotenv()

MODEL = 'gpt-4o-min'
llm = ChatOpenAI(model = MODEL, reasoning_effort="none", max_tokens=1000, temperature=0.7) 

class Agent:
    def __init__(self, name: str, role: str, skills: List[str]):
        self.name  = name
        self.role = role
        self.skills = skills
        self.llm = llm
    def process(self, task: str, context: List[Dict]):
        messages = [
            SystemMessage(content = f"You are {self.name}, a {self.role}. Your skills include: {self.skills}. Response your task based on your role and skills")
        ]

        if context:
            for msg in context:
                if msg['role'] == 'human':
                    messages.append(HumanMessage(content = msg['content']))
                elif msg['role'] == 'ai':
                    messages.append(AIMessage(content = msg['content']))

        messages.append(HumanMessage(conent = task))
        response = self.llm.invoke(messages)

        return response.content


class HistoryResearchAgent(Agent):
    def __init__(self):
        super().__init__("Clio", "History Research Specialist", ["deep knowledge of historical events", "understanding of historical contexts", "identifying historical trends"])


class DataAnalsisAgent(Agent):
    def __init__(self):
        super().__init__("Data", "Data Analysis Expert", ["interpreting numerical data", "statistical analysis", "data visualization description"])
    

"""
History data collaboration system class
"""
class HistoryDataCollaborationSystem:
    def __init__(self):
        self.history_agent = Agent("Clio", "History Research Specialist", ["deep knowledge of historical events", "understanding of historical contexts", "identifying historical trends"])
        self.data_agent = Agent("Data", "Data Analysis Expert", ["interpreting numerical data", "statistical analysis", "data visualization description"])

    def solve(self, task: str, timeout: int = 300)-> str:
        start_time = time.time()
        context =[]
        steps = [
            (research_historical_context, self.history_agent),
            (identify_data_needs, self.data_agent),
            (provide_historical_data, self.history_agent),
            (analyze_data, self.data_agent),
            (synthesize_final_answer, self.history_agent)
        ]
        
        for step_func, agent in steps:
            if time.time() - start_time > timeout:
                return "Operation timed out. The process took too long to complete."
            try:
                result = step_func(agent, task, context)
                if isinstance(result, str):
                    return result  # This is the final answer
                context = result
            except Exception as e:
                return f"Error during collaboration: {str(e)}"
        
        print("\n✅ Collaboration complete. Final answer synthesized.\n")
        return context[-1]["content"]

"""
----------------------------------------------------------------
Function for the collaboration system
----------------------------------------------------------------
"""


def research_historical_context(history_agent, task: str, context: List) -> List:
    """
    Research historical context
    """
    history_task = f"Provide relevant historical context and information for the following tasks: {task}"
    history_result = history_agent.process(history_task)
    context.append({'role': 'ai', 'content': f"History agent: {history_result}"})
    return context


def identify_data_needs(data_agent, task: str, context: List) -> List:
    """
    identify data need  based on historical context
    """
    historical_context = context[-1]['content']
    data_need_task = f"Based on the historical context, what specific data or satictical information would be helpful for the answer or original question? Historical context: {historical_context}"
    data_need_result = data_agent.process(data_need_task, context)
    context.append({"role": 'ai', "content": f"Data need: {data_need_result[:100]}"})
    return context


def provide_historical_data(history_agent, task: str, context: List) -> List:
    """
    Providing relevant historical data
    """

    data_needs = context[-1]['content']
    data_provision_task = f"Base on the data needs identified, providing relevant historical data or statistics. Data needs: {data_needs}"
    data_provision_result = history_agent.process(data_provision_task, context)
    context.append({"role": "ai", "content": f"History Agent: {data_provision_result}"})
    print(f" Historical data provided: {data_provision_result[:100]}...\n")
    return context
def analyze_data(data_agent, task: str, context: list) -> list:
    print("📈 Data Agent: Analyzing historical data...")
    historical_data = context[-1]["content"]
    analysis_task = f"Analyze the historical data provided and describe any trends or insights relevant to the original task. Historical data: {historical_data}"
    analysis_result = data_agent.process(analysis_task, context)
    context.append({"role": "ai", "content": f"Data Agent: {analysis_result}"})
    print(f"💡 Data analysis results: {analysis_result[:100]}...\n")
    return context

def synthesize_final_answer(history_agent, task: str, context: list) -> str:
    print("🏛️ History Agent: Synthesizing final answer...")
    synthesis_task = "Based on all the historical context, data, and analysis, provide a comprehensive answer to the original task."
    final_result = history_agent.process(synthesis_task, context)
    return final_result




if __name__ =="__main__":
    collaboration_system = HistoryDataCollaborationSystem()

    question = "How did urbanization rates in Europe compare to those in North America during the Industrial Revolution, and what were the main factors influencing these trends?"
    result = collaboration_system.solve(question)


    print(result)