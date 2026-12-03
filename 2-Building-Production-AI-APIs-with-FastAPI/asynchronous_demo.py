import time, uvicorn
import asyncio
from fastapi import FastAPI

app = FastAPI()

# Simulating llm calls

async def call_openai():
    print("Called OpenAI")
    
    await asyncio.sleep(5)
    
    print("Connected OpenAI")
    
    return "Response from OpenAI"

async def call_gemini():
    print("Called gemini")
    
    await asyncio.sleep(5)
    
    print("Connected gemini")
    
    return "Response from gemini"

async def call_groq():
    print("Called groq")
    
    await asyncio.sleep(5)
    
    print("Connected groq")
    
    return "Response from groq"

@app.get("/async")
async def sync_example():
    start_time=time.time()
    
    # gather runs all tasks concurrently
    result=await asyncio.gather( 
        call_openai(),
        call_gemini(),
        call_groq()
    )
    
    end_time = time.time()
    
    return{
        "message":"calls completed",
        "time taken":f"{end_time-start_time:.2f}"
    }

# Main
if __name__ == "__main__":
    uvicorn.run("asynchronous_demo:app", 
                host="127.0.0.1", 
                port=8000, 
                reload=True)
