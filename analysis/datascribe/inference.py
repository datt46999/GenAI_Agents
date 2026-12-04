"""
Define inference agent. This agent's role is to answer any database analysis question.


Using analyze_question_with_graph to query db_graph to get contextual information relationship about the database relationships related to the user query.


In this will using the networkX

##################################################################################################################
### In production will using something like 4neoj   which would enable for much more sophisticated retrieval. ####
##################################################################################################################


create_chat_prompt
analyze_question_with_graph
query



agent execute:
user input-> agent Executor-> agent+ llm -> tool executor-> llm recevies tool result ->  final response
"""
import networkx as nx
import json

from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

# from dotenv import load_dotenv
# load_dotenv()

from config import *


class InferenceAgent:
    """
    This agent will be answer any databate analysis question
    """

    def __init__(self):
        """
        Initialize with configuration, tool and toolkit
        """
        self.config = Config()
        self.toolkit = SQLDatabaseToolkit(db=self.config.db_engine, llm=self.config.llm)
        self.tools = self.toolkit.get_tools()
        self.chat_prompt = self.create_chat_prompt()


        self.agent = create_tool_calling_agent(
            llm = self.config.llm,
            prompt = self.chat_prompt,
            tools = self.tools
        )

        self.agent_executor = AgentExecutor()
    def create_chat_prompt(self)-> ChatPromptTemplate:
        """
        create system prompt  to guide the LLM's behavior  and response format
        """

        system_message = SystemMessagePromptTemplate.from_template(
            """
            You are a database inference expert for a SQLLite database name{db_name}.
            Your job is to answer questions by query the database and provide clear, accurate results.

            Rules:
            1. ONLY execute queries that retrieve data.
            2. DO NO provide analysis and recommendation.
            3. Format response as:
                Query Executed: [the SQL query used]
                Results: [the query results]
                Summary: [brief factual summary of the findings]
            4. Keeps response focused on data only
            """
        )
        human_message = HumanMessagePromptTemplate.from_template("{input}\n\n{agent_scratchpad}")

        # Combine system and human message templates into a chat prompt
        return ChatPromptTemplate.from_messages([system_message, human_message])

    
    def analyze_question_with_graph(self, db_graph: nx.Graph, question: str)-> dict:
        """
        analyze the user question in the context of the graph database
        structure result:
        {
            'tables': [],
            'relationships': [],
            'columns': [],
            'possible_paths': []
        }
        """

        question_lower = question.lower()


        # structure result:
        analysis = {
            'tables': [],
            'relationships': [],
            'columns': [],
            'possible_paths': []
        }

        for node in db_graph.nodes():
            node_data = db_graph.nodes[node]

            if 'tableName' not in node_data:
                continue

            table_name = node_data['tableName'].lower()
            if not (table_name in question_lower or
                    table_name.rstrip('s') in question_lower or
                    f"{table_name}s" in question_lower):
                continue

            print(f"  📦 Found relevant table: {node_data['tableName']}")
            table_info = {'name': node_data['tableName'], 'columns': []}

            # Find matching columns connected to the table
            for neighbor in db_graph.neighbors(node):
                col_data = db_graph.nodes[neighbor]
                if 'columnName' in col_data and col_data['columnName'].lower() in question_lower:
                    table_info['columns'].append({
                        'name': col_data['columnName'],
                        'type': col_data['columnType'],
                        'table': node_data['tableName']
                    })
                    print(f"    📎 Found relevant column: {col_data['columnName']}")

            analysis['tables'].append(table_info)

        return analysis


    def query(self, text: str, db_graph) -> str:
        """
        Execute a query string graph-based analysis or standard prompt
        """

        try:
            if db_graph:
                graph_analysis = self.analyze_question_with_graph(db_graph, text)

                enhanced_prompt = f"""
                Database Structure Analysis:
                - Available Tables: {[t['name']for t in graph_analysis['tables']]}
                - Database Relationships: {graph_analysis['possible_paths']}

                User Question: {text}

                Use this structure information to form an accurate query.
                """

                # print(f"\n📝 Enhanced prompt created with graph context")
                return self.agent_executor.invoke({"input": enhanced_prompt, "db_name": self.config.db})['output']

            print(f"\n⚡ No graph available, executing standard query: '{text}'")
            return self.agent_executor.invoke({"input": text, "db_name": self.config.db})['output']

        except Exception as e:
            # Handle errors during query processing
            print(f"\n❌ Error in inference query: {str(e)}")
            return f"Error processing query: {str(e)}"