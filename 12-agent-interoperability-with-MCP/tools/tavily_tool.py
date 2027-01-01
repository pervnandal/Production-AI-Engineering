from tavily import TavilyClient
import os
from dotenv import load_dotenv

load_dotenv()

clinet = TavilyClient(os.getenv("TAVILY_API_KEY"))

def tavily_search(query: str):
    response = clinet.search(query=query, max_results=5)
    
    results = []
    for i,r in enumerate(response['results'],start=1):
        title = r.get("title","UNKNOWN")
        url = r.get("url","")
        snippet = r.get("content","").strip()
        
        # keep only first 300 chars to avoid wall-of-text
        if len(snippet)>300:
            snippet=snippet[:300].rsplit(" ",1)[0]+"..."
        results.append(f"{i}. **{title}**\n {url}\n {snippet}")
    return "\n\n".join(results)