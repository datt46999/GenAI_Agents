import os 
import inspect

from langgraph.graph import StateGraph, END

from config import *
from healing_code import *
from debug_code import *


def error_router(state: State):
    if state.error:
        return 'bug_report_node'
    else:
        return END

def memory_filter_router(state: State):
    if state.memory_search_results:
        return 'memory_filter_node'
    else:
        return 'memory_generation_node'


def memory_generation_router(state: State):
    if state.memory_ids_to_update:
        return 'memory_modification_node'
    else:
        return 'memory_generation_node'


def memory_update_router(state: State):
    if state.memory_ids_to_update:
        return 'memory_modification_node'
    else:
        return 'code_update_node'   


def create_graph():
    builder = StateGraph(State)

    # Add nodes to the graph
    builder.add_node('code_execution_node', code_execution_node)
    builder.add_node('code_update_node', code_update_node)
    builder.add_node('code_patching_node', code_patching_node)
    builder.add_node('bug_report_node', bug_report_node)
    builder.add_node('memory_search_node', memory_search_node)
    builder.add_node('memory_filter_node', memory_filter_node)
    builder.add_node('memory_modification_node', memory_modification_node)
    builder.add_node('memory_generation_node', memory_generation_node)


    # Add edges to the graph
    builder.set_entry_point('code_execution_node')
    builder.add_conditional_edges('code_execution_node', error_router)
    builder.add_edge('bug_report_node', 'memory_search_node')
    builder.add_conditional_edges('memory_search_node', memory_filter_router)
    builder.add_conditional_edges('memory_filter_node', memory_generation_router)
    builder.add_edge('memory_generation_node', 'code_update_node')
    builder.add_conditional_edges('memory_modification_node', memory_update_router)

    builder.add_edge('code_update_node', 'code_patching_node')
    builder.add_edge('code_patching_node', 'code_execution_node')

    return builder.compile()


def execute_self_healing_code_system(graph, function, arguments):

    state = State(
        error=False,
        function=function,
        function_string=inspect.getsource(function),
        arguments=arguments,
    )
    
    return graph.invoke(state)