"""
Implemnt web-research assistant that combines web search  capabilities with AI powered sunnarization.

In the age of information overload, effecient extraction knowledge from the vast expanse of the internet is increasingly challenging. This tool addresses serveral key pain points:

1. Time consumption in manual web sereaches.
2. Information overload from multiple sources
3. Difficulty quickly grasping key points from lengthy articles
4.  Need for focused research on specific websites


Methob details:
- Web search process 
- summarization approach
- Integratio Output
"""
import os
import requests
import re




from dotenv import load_dotenv
from pydantic import BaseModel, Field, Optional, Tuple
from bs4 import BeautifulSoup
from typing import List, Dict, Any

from langchain_community.tools import  DuckDuckGoSearchResults
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate


load_dotenv()

"""
=================================
config
=================================
"""
MODEL_NAME = "gpt-4o-mini"

search = DuckDuckGoSearchResults()
class SummarizeText(BaseModel):
    """
    Model for text summarization
    """

    text : str = Field(..., title = "Text summarize", description ="The text to be summarized")



"""
===============================
Helper function
===============================
"""
def parse_search_result(results_string: str)-> List[Dict]:
    """
    Parse a string representation of search result into a list of discriptionaries
    """

    results =[]
    entries = results_string.split(", snippet: ")
    for entry in entries[1:]: # skip the first slipt as it's empty
        parts = entry.split(', title: ')
        if len(parts) == 2:
            snippet = parts[0]
            title_link = parts[1].split(', link: ')
            if len(title_link) == 2:
                title, link = title_link
                results.append({
                    'snippet': snippet,
                    'title': title,
                    'link': link
                })
    return results

def fetch_article_content(url: str, fallback_snippet: str = '', max_chars: int = 3000)-> str:
    """
    Fetch the actual article content from a URL

    Fall back to the search result snippet if the URL can not be fetched

    """
    if not url:
        return fallback_snippet
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (compatible; research-bot/1.0)'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        # Skip non-HTML responses (PDFs, images, binaries) since BeautifulSoup
        # would either yield garbage or a large blob that wastes LLM tokens.
        content_type = response.headers.get('Content-Type', '').lower()
        if 'html' not in content_type:
            print(f"Skipping non-HTML content from {url} (Content-Type: {content_type or 'unknown'}).")
            return fallback_snippet
        soup = BeautifulSoup(response.text, 'html.parser')
        # Remove non-content elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            tag.decompose()
        text = soup.get_text(separator=' ', strip=True)
        # Collapse whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        if text:
            return text[:max_chars]
        return fallback_snippet
    except Exception as e:
        print(f"Could not fetch content from {url}: {e}. Using snippet instead.")
        return fallback_snippet


def perform_web_search(query: str, specific_site: Optional[str] = None) -> Tuple[List[str], List[Tuple[str, str]]]:
    """
    Perform a web search based on query, Optionally including a specific website 
    """
    try: 
        if specific_site:
            specific_query = f"site:{specific_site} {query}"
            specific_results = search.invoke(specific_query)
            specific_parsed = parse_search_result(specific_results)

            general_query = f"-site:{specific_site} {query}"
            general_results = search.invoke(general_query)
            general_parsed = parse_search_result(general_results)
            
            combined_results = (specific_parsed + general_parsed)[:3]
        else:
            # print(f"Searching for: {query}")
            web_results = search.invoke(query)
            # print(f"Web results: {web_results}")
            combined_results = parse_search_result(web_results)[:3]
        
        # Fetch actual article content from each URL; fall back to snippet if unavailable
        web_knowledge = [
            fetch_article_content(result.get('link', ''), fallback_snippet=result.get('snippet', ''))
            for result in combined_results
        ]
        sources = [(result.get('title', 'Untitled'), result.get('link', '')) for result in combined_results]
        
        print(f"Processed sources: {sources}")
        return web_knowledge, sources
    except Exception as e:
        print(f"Error in perform_web_search: {str(e)}")
        import traceback
        traceback.print_exc()
        return [], []


def summarize_text(text: str, source: Tuple[str, str]) -> str:
    """Summarize the given text using OpenAI's language model."""
    try:
        llm = ChatOpenAI(temperature=0.7, model=MODEL_NAME, reasoning_effort="none")  
        prompt_template = "Please summarize the following text in 1-2 bullet points:\n\n{text}\n\nSummary:"
        prompt = PromptTemplate(
            template=prompt_template,
            input_variables=["text"],
        )
        summary_chain = prompt | llm
        input_data = {"text": text}
        summary = summary_chain.invoke(input_data)
        
        summary_content = summary.content if hasattr(summary, 'content') else str(summary)
        
        formatted_summary = f"Source: {source[0]} ({source[1]})\n{summary_content.strip()}\n"
        return formatted_summary
    except Exception as e:
        print(f"Error in summarize_text: {str(e)}")
        return ""
"""
Main Search and Summarize Function
"""

def search_summarize(query: str, specific_site: Optional[str] = None) -> str:
    """Perform a web search and summarize the results."""
    web_knowledge, sources = perform_web_search(query, specific_site)
    
    if not web_knowledge or not sources:
        print("No web knowledge or sources found.")
        return ""
    
    summaries = [summarize_text(knowledge, source) for knowledge, source in zip(web_knowledge, sources) if summarize_text(knowledge, source)]
    
    combined_summary = "\n".join(summaries)
    return combined_summary