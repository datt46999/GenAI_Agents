from config import State, llm


from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage

def code_execution_node(state: State):
    ''' Run Arbitrary Code '''
    try:
        print('\nRunning Arbitrary Function')
        print('--------------------------\n')
        result = state.function(*state.arguments)
        print('\nArbitrary Function Ran Without Error')
        print(f'Result: {result}')
        print('---------------------------------------\n')
    except Exception as e:
        print(f'Function Raised an Error: {e}')
        state.error = True
        state.error_description = str(e)
    return state

def code_update_node(state: State):
    """
    Update arbitrary code
    """
    prompt = ChatPromptTemplate.from_template(
        """
        You are tasked with fixing a Python function that raised and error.
        Function: {function_string}
        Error: {error_description}
        
        You must provide a fix for the parsent error only.
        The bug fix should handle the thrown error case gracefully by returning an errror message.
        Do not raise an error in  your fix bugs.
        The function must be use extract same  name and parameters.
        Your response must contain only the function definition with no additional text.
        Your response must not contain any additional fromatting, such as code delimiters or language declarations.
        """
    )

    message  = HumanMessage(content = prompt.format(function_string=state.function_string, error_description=state.error_description))
    new_function_string = llm.invoke([message]).content.strip()

    print('\n🐛 Buggy Function')
    print('-----------------\n')
    print(state.function_string)
    print('\n🩹 Proposed Bug Fix')
    print('-------------------\n')
    print(new_function_string)
    
    state.new_function_string = new_function_string
    return state

def code_patching_node(state: State):
    """
    Fix arbitrary code
    """

    try:
        print('\n*******************')
        print('\n❤️‍🩹 Patching code...')
        # Store the new function as a string
        new_code = state.new_function_string
        
        # Create namespace for new function
        namespace = {}
        
        # Execute new code in namespace
        exec(new_code, namespace)
        
        # Get function name dynamically
        func_name = state.function.__name__
        
        # Get the new function using dynamic name
        new_function = namespace[func_name]
        
        # Update state
        state.function = new_function
        state.error = False

        # Test the new function
        result = state.function(*state.arguments)

        print('...patch complete 😬\n')
                
    except Exception as e:
        print(f'...patch failed: {e}')
        print(f'Error details: {str(e)}')

    print('******************\n')
    return state

