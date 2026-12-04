"""
This agents is help the supervisor agent to plan and delegate the step of other step.

This agent break the user request down into steps then tags actions with agent it needs to delegate to, then handls the plan back to the Supervisor to executor and delegate
"""

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate

from config import Config


class PlannerAgent:
    def __init__(self):
        """
        Initialize configuration and planning prompt
        """
        self.config  = Config
        self.planner_prompt = self.create_planner_prompt()
    def create_planner_prompt(self):
        """
        Define the system template for planning instructions
        """

        system_template = """
        You are a friendly planning agent that create specific plans to answer questions about THID database only.

        Available actions:
        1. Inference: [query] - Use this prefix for database queries.
        2. General: [response] - Use this prefix for friendly response.

        Create a SINGLE, SEQUENTIAL plan where:
        - Each step should be exactly ONE line.
        - Each step much start with either 'Inference:' or 'General:'
        - Steps much be in logical order
        - DO NOT repeat step
        - Keep the plan minimal and focused

        Example format:
        Inference: Get all artists from the database
        Inference: Count tracks per artist
        General: Provide the results in the friendly way
        """
        human_template = "Question: {question}\n\nCreate a focused plan with appropriate action steps."

        # combine prompt system with humen message template into chat prompt
        return ChatPromptTemplate.from_messages(
            [
            SystemMessagePromptTemplate.from_template(system_template),
            HumanMessagePromptTemplate.from_template(human_template)
            ]
        )
    def create_plan(self, question: str)-> list:
        """
        Generate step by step plan to answer the given answer.
        """ 
        try: 
            response = self.config.llm.invoke(self.planner_prompt.format(question = question))
            steps = [step.strip() for step in response.content.split('\n')
                        if step.strip() and not step.lower() =='plan:']
    
            if not steps:
                    return ["General: I'd love to help you explore the database! What would you like to know?"]
    
            return steps

        except Exception as e:
            # Log and handle errors during plan creation
            # logger.error(f"Error creating plan: {str(e)}", exc_info=True)
            return ["General: Error occurred while creating plan"]

