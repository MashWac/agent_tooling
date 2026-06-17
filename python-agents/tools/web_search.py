import json
from ddgs import DDGS

def web_search(query: str, max_results: int = 5) -> str:
    """Search the web for a given query and return a summary of results."""
    try:
        max_results = int(max_results)
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(r)
        
        if not results:
            return "No results found."
        return json.dumps(results, indent=2)
    except Exception as e:
        return f"Error executing web search: {str(e)}"
