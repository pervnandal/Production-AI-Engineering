from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import uvicorn
import asyncio

app = FastAPI()

async def stream_agent():
    # simulated agent workflow
    steps = [
            "Understanding your question...",
            "Searching knowledge base...",
            "Calling external tool...",
            "Analyzing tool result...",
            "Generating final answer..."
        ]
    
    # Stream each work flow steps
    for step in steps:
        await asyncio.sleep(1)
        
        yield f"data: {step}\n\n"
    
    # Send/stream final answer
    yield(
        "data: Final answer: "
        "Here is what i found.\n\n"
    )

@app.get("/stream")
async def stream_response():
    return StreamingResponse(
        stream_agent(),
        media_type="text/event-stream"
    )

# Main
if __name__ == "__main__":
    uvicorn.run("streaming_agent:app", 
                host="127.0.0.1", 
                port=8000, 
                reload=True)