import networkx as nx
import json
import re

# from networkx.drawing.nx_pydot import graphviz_layout
from networkx.drawing.nx_agraph import graphviz_layout

from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain_classic.agents import create_tool_calling_agent, AgentExecutor

# from dotenv import load_dotenv
# load_dotenv()

from config import *

class DiscoveryAgent:
    """
    Look at a database, identified tables, columns and foreing keys,
    return graph object of the relations.
    """

    def __init__(self):
        """
        Initilize configuration and toolkit , add custom tool setup custom tool and configure agent execute
        """
        self.config = Config()
        self.toolkit = SQLDatabaseToolkit(db = self.config.db_engine, llm = self.config.llm_gpt4)
        self.tools = self.toolkit.get_tools()

        # add custom tool
        self.chat_prompt = self.create_chat_prompt()
        self.agent = create_tool_calling_agent(
            llm =self.config.llm_gpt4,
            prompt = self.chat_prompt,
            tools = self.tools
        )

        # configure agent execute
        self.agent_execute = AgentExecutor.from_agent_and_tools(
            agent = self.agent,
            tools = self.tools,
            verbose = True,
            handle_parsing_errors=True,
            max_iterations=15
        )
    def run_query(self, q):
        """
        Execute a SQL query using the configure datebase engine
        """
        return self.config.db_engine.run(q)
    def create_chat_prompt(self):
        """
        create system message template for generation SQL response
        """
        system_message = SystemMessagePromptTemplate.from_template(
            """
            You are an AI assistant for querying a SQLLite database named {db_name}.
            Your responses should be formatted as json only.
            Always strive for clarity, terseness and conciseness in your responses.
            Return a json array with all the tables, using the example below:

            Example output:
            ```json
            [
                {{
                    tableName: [NAME OF TABLE RETURNED],
                    columns: [
                        {{
                            "columnName": [COLUMN 1 NAME],
                            "columnType": [COLUMN 1 TYPE],
                            "isOptional": [true OR false],
                            "foreignKeyReference": {{
                                "table": [REFERENCE TABLE NAME],
                                "column": [REFERENCE COLUMN NAME]
                            }}
                        }},
                        {{
                            "columnName": [COLUMN 2 NAME],
                            "columnType": [COLUMN 2 TYPE],
                            "isOptional": [true OR false],
                            "foreignKeyReference": {{
                                "table": [REFERENCE TABLE NAME],
                                "column": [REFERENCE COLUMN NAME]
                            }}
                        }}
                    ]
                }}
            ]
            ```

            ## mandatory
            only output json
            do not put any extra commentary
            """
        )
        human_message = HumanMessagePromptTemplate.from_template("{input}\n\n{agent_scratchpad}")
        return ChatPromptTemplate.from_messages([system_message, human_message])

    def discover(self)-> nx.Graph:
        """
        Perform schema discovery and return the graph representation
        """

        prompt = "For all the table on this database, show the table name, column name, it is optional. Also show foregin key references to other columns. Do not show examples. Output only as json."
        response = self.agent_execute.invoke({'input': prompt, 'db_name': self.config.db})

        graph = self.jsonToGraph(response)
        return graph

    def jsonToGraph(self, response):        
        """
        Parse the json response into a format suitable for graph generate
        """
        output_ = response['output']
        return self.parseJson(output_)
    def parseJson(self, output_):
        """
        parse json output and construct a graph of the database schema
        """

        m = re.search(r"```(?:json)?\s*(.*?)```", output_, re.S)
        j = m.group(1) if m else output_[output_.find('['):output_.rfind(']') + 1]
        data = json.loads(j)

        G = nx.Graph()  # Initialize a new graph
        nodeIds = 0  # Track table nodes
        columnIds = len(data) + 1  # Track column nodes
        labeldict = {}  # Store node labels for visualization
        canonicalColumns = {}  # Map table-column pairs to column node IDs

        # Add tables and columns as nodes in the graph
        for table in data:
            nodeIds += 1
            G.add_node(nodeIds)
            G.nodes[nodeIds]['tableName'] = table["tableName"]
            labeldict[nodeIds] = table["tableName"]

            for column in table["columns"]:
                columnIds += 1
                G.add_node(columnIds)
                G.nodes[columnIds]['columnName'] = column["columnName"]
                G.nodes[columnIds]['columnType'] = column["columnType"]
                G.nodes[columnIds]['isOptional'] = column["isOptional"]
                labeldict[columnIds] = column["columnName"]
                canonicalColumns[table["tableName"] + column["columnName"]] = columnIds
                G.add_edge(nodeIds, columnIds)

        # Add edges for foreign key relationships
        for table in data:
            for column in table["columns"]:
                if column["foreignKeyReference"] is not None:
                    this_column = table["tableName"] + column["columnName"]
                    reference_column_ = column["foreignKeyReference"]["table"] + column["foreignKeyReference"]["column"]
                    G.add_edge(canonicalColumns[this_column], canonicalColumns[reference_column_])

        return G