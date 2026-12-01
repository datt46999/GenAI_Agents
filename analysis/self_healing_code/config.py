import chromadb

from typing import Callable

from pydantic import BaseModel

from langchain_openai import ChatOpenAI

MODEL = "gpt-4o-mini"  
llm = ChatOpenAI(model=MODEL, reasoning_effort="none")  

chroma_client = chromadb.Client()


collection = chroma_client.create_collection(name='bug-reports')
class State(BaseModel):

    function: Callable
    function_string: str
    arguments: list
    error: bool
    error_description: str = ''
    new_function_string: str = ''
    bug_report: str = ''
    memory_search_results: list = []
    memory_ids_to_update: list = []