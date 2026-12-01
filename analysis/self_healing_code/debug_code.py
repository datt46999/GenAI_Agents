import collection
import uuid
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage

from config import State, llm

def bug_report_node(state: State):
    """
    generate bug report
    """
    prompt = ChatPromptTemplate.from_template(
        """
        You are tasked for generating bugs report for a Python function that raised an error.
        Function: {function_string},
        Error: {error_description}
        Your response must be a comprehensive string including only crucial information on the bug report.
        """
    )
    message = HumanMessage(content=prompt.format(function_string=state.function_string, error_description=state.error_description))
    bug_report = llm.invoke([message]).content.strip()

    print('\n📝 Generating Bug Report')
    print('------------------------\n')
    print(bug_report)

    state.bug_report = bug_report
    return state



def memory_search_node(state: State):
    """
    Find memories relevant to the current bug report
    """
    prompt = ChatPromptTemplate.from_template(
        """
        You are tasked with archiving a bugs report for a python function that raise an error.
        Bug Report: {bug_report}.
        Your response must be a concise string including only crucial information on the bug report for future reference.
        Format: # function_name ## error_description ### error_analysis
        """
    )

    message = HumanMessage(content=prompt.format(
        bug_report=state.bug_report,
    ))
    
    response = llm.invoke([message]).content.strip()

    results = collection.query(query_texts=[response])

    print('\n🔎 Searching bug reports...')
    if results['ids'][0]:
        print(f'...{len(results["ids"][0])} found.\n')
        print(results)
        state.memory_search_results = [{'id':results['ids'][0][index], 'memory':results['documents'][0][index], 'distance':results['distances'][0][index]} for index, id in enumerate(results['ids'][0])]
    else:
        print('...none found.\n')
            
    return state


def memory_filter_node(state: State):
    """
    Filter out 30% of results to ensure the relevance of the memories being updated
    """
    for memory in state.memory_search_results:
        if memory['distance'] < 0.3:
            state.memory_ids_to_update.append(memory['id'])

    # if state.memory_ids_to_update:
    #     print(f'...{len(state.memory_ids_to_update)} selected.\n')
    # else:
    #     print('...none selected.\n')
            

    return state

def memory_generation_node(state: State):
    """
    Condense the bug report before storing it to the vector database 
    Generate relevant memories based on new bug report
    """

    prompt = ChatPromptTemplate.from_template(
        """
        You are tasked with archiving a bug report for a Python function that raised an error.
        Bug Report: {bug_report}.
        Your response must be a concise string including only crucial information on the bug report for future reference.
        Format: # function_name ## error_description ### error_analysis
        """
    )
    
    message = HumanMessage(content=prompt.format(
        bug_report=state.bug_report,
    ))
    
    response = llm.invoke([message]).content.strip()

    # print('\n💾 Saving Bug Report to Memory')
    # print('------------------------------\n')
    # print(response)

    id = str(uuid.uuid4())
    collection.add(
        ids=[id],
        documents=[response],
    )        
    return state


def memory_modification_node(state: State):
    ''' Modify relevant memories based on new interaction '''
    prompt = ChatPromptTemplate.from_template(
        'Update the following memories based on the new interaction:'
        'Current Bug Report: {bug_report}'
        'Prior Bug Report: {memory_to_update}'
        'Your response must be a concise but cumulative string including only crucial information on the current and prior bug reports for future reference.'
        'Format: # function_name ## error_description ### error_analysis'
    )
    memory_to_update_id = state.memory_ids_to_update.pop(0)
    state.memory_search_results.pop(0)
    results = collection.get(ids=[memory_to_update_id])
    memory_to_update = results['documents'][0]
    message = HumanMessage(content=prompt.format(
        bug_report=state.bug_report,
        memory_to_update=memory_to_update,
    ))
    
    response = llm.invoke([message]).content.strip()
    
    # print('\nCurrent Bug Report')
    # print('------------------\n')
    # print(memory_to_update)
    # print('\nWill be Replaced With')
    # print('---------------------\n')
    # print(response)
    
    collection.update(
        ids=[memory_to_update_id],
        documents=[response],
    )
        
    return state