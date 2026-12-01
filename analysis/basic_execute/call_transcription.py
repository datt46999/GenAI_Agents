"""
In sales enviroments, analyzing call transcription can provide valuable insight into customer behavior, agent performance and oppotunities for improvement. 
By automating process the transcription and analysis, business can save times, enhance model training and improve their customer  interaction.
Components:
- Audio transcription
- Call analysis
- Task Automation
- Report generation


install
langchain langchain-openai langchain-community crewai crewai-tools pydub ffmpeg-python onnxruntime requests
"""

from langchain_community.document_loaders.parsers import OpenAIWhisperParser
from langchain_core.documents.base import Blob

from dotenv import load_dotenv
from textwrap import dedent
from crewai import Task, Agent, Crew, LLM
from langchain_openai import ChatOpenAI
import asyncio



"""
=======================================
Audio transcription
=======================================
"""
MODEL ="gpt-4" 
TRANSCRIBE_MODEL = "gpt-transcribe"
parser = OpenAIWhisperParser(model=TRANSCRIBE_MODEL)

def transcribe_audio(audio_task: str) -> str:
    """
    transcribing audio from given file path
    Args:
        audio_path (str): The path to the audio file to be transcribed.

    Returns:
        str: The transcribed text from the audio.
    """
    try: 
        audio_blob = Blob(path= audio_task)
        documents = parser.lazy_parse(blob=audio_blob)

        # Collect and return the transcription as a single string
        transcription = ""
        for doc in documents:
            transcription += doc.page_content

        return transcription

    except Exception as e:
        print(f"Error during transcription: {e}")
        return ""


"""
=======================================
Call analysis 
=======================================
"""
class MyAgents():
    # Define the agents
    def call_analysis_agent(self, model):
        return Agent(
            role="AI-Powered Call Analyzer",
            goal="Provide actionable insights and advanced performance analysis from sales call transcriptions, empowering agents to close deals more effectively.",
            backstory="The AI-Powered Call Analyzer evaluates sales conversations by using sentiment analysis, identifying pain points, and providing detailed recommendations for improved outcomes.",
            verbose=True,
            allow_delegation=False,
            llm=model
        )

class MyTasks():
    """
    Define the task for analyzing the transcription
    """
    def call_analysis_task(self, transcription, call_analysis_agent):
        return Task(
            description = dedent(f"""
            Analyze a sales call transcription between a customer and an agent.
                Generate a detailed and comprehensive report that includes:

                - Sentiment Analysis: Evaluate the customer's tone and mood throughout the call.
                - Key Phrases: Extract critical phrases that indicate interests, concerns, or objections.
                - Customer Pain Points: Identify specific issues or obstacles the customer expressed during the call.
                - Agent Effectiveness Score: Provide a score out of 10 evaluating the agent's performance in handling the call.
                - Sales Opportunities: Highlight any opportunities for upselling or cross-selling.
                - Competitor Mentions: Note if the customer referred to competitors and what was mentioned.
                - Call Engagement: Analyze how engaged the customer was during the conversation (e.g., level of questions asked, responsiveness, and tone).
                - Recommendations: Offer tailored advice for the agent to improve their approach in future calls.
                - Actionable Insights: Provide clear next steps for both the agent and the customer, with assigned responsibilities and timelines.

                Structure your response as a JSON object with the following keys:
                - sentiment_analysis
                - key_phrases
                - customer_pain_points
                - agent_effectiveness_score
                - sales_opportunities
                - competitor_mentions
                - call_engagement
                - recommendations
                - actionable_insights

                If any key is not relevant or no information is found, explicitly state "No relevant information found" for that key.
                The JSON must be concise, structured, and professional.

                Here is the transcription for analysis:
                {transcription}
        
        """),

        expected_output=dedent("""
                {
                    "sentiment_analysis": "Describe the sentiment of the customer interaction, including any notable emotional tone or reservations.",
                    "key_phrases": [
                        "List key phrases that capture the customer's main interests, concerns, or preferences."
                    ],
                    "customer_pain_points": [
                        "List specific challenges, objections, or concerns raised by the customer during the conversation."
                    ],
                    "agent_effectiveness_score": "Provide a rating or score based on the agent's performance, including aspects like communication, problem-solving, and empathy.",
                    "sales_opportunities": [
                        "Identify potential sales opportunities based on the conversation, such as upselling or cross-selling.",
                        "Include any suggestions that could drive revenue or offer value to the customer."
                    ],
                    "competitor_mentions": "Mention any competitors that were brought up by the customer and relevant context (e.g., features, pricing, service).",
                    "call_engagement": "Describe the level of customer engagement during the call, noting any periods of silence, hesitation, or active discussion.",
                    "recommendations": "Provide strategic recommendations based on the analysis of the conversation, aimed at improving the interaction or future sales success.",
                    "actionable_insights": [
                        {
                            "action": "Describe specific actions that can be taken to address the customer's concerns or enhance the sales process.",
                            "assigned_to": "Specify the individual or team responsible for the action.",
                            "timeline": "Provide a timeframe or deadline for completing the action."
                        },
                    ]
                }
            """),
            agent=call_analysis_agent
        )


"""
=============================
Task execute
=============================
"""
async def get_final_answer(transcription):
    """
    define function that will transcibe the audio
    """

    llm = LLM(model=MODEL, temperature=0.7, reasoning_effort="none")

    # Define the Agents
    my_agents = MyAgents()
    better_call_analysis_agent = my_agents.call_analysis_agent(llm)

    # Define the Tasks
    my_tasks = MyTasks()
    better_call_analysis_task = my_tasks.call_analysis_task(transcription, better_call_analysis_agent)

    # Start the Crew
    crew = Crew(
        agents=[better_call_analysis_agent],
        tasks=[better_call_analysis_task],
        verbose=True,
    )

    # Get the result from the crew. This function is async, so use kickoff_async:
    # CrewAI refuses a synchronous kickoff() inside a running event loop.
    result = await crew.kickoff_async()

    return result

async def process():
    audio_path = "./dog.mp3"  # Replace with the actual path to your audio file
    transcribed_text = transcribe_audio(audio_path)

    if transcribed_text:
        print("Transcribed Text:\n", transcribed_text)

        # Get the final conversation result after analysis
        analysis_result = await get_final_answer(transcribed_text)
        print("\nAnalysis Result:\n", analysis_result)

if __name__ =="__main__":
    asyncio.run(process())