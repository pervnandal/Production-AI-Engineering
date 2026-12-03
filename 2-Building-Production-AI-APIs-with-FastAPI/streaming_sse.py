from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import uvicorn
import asyncio

app = FastAPI()

async def generate_tokens():
    # Normally these tokens come for LLM, here we have simulated it for simplicity
    
    tokens=[
        'Machine ',
        'learning ',
        'allows ',
        'computers ',
        'to ',
        'learn ',
        'from ',
        'data.'
    ]
    
    # going through each token
    for token in tokens:
        # small delay for stream to visible
        await asyncio.sleep(0.5)
        
        # yield sends one piece at a time
        # sse format-> data: something\n\n
        yield f"data: {token}\n\n"

@app.get("/stream")
async def stream_response():
    return StreamingResponse(
        generate_tokens(),
        media_type="text/event-stream"
    )

# Main
if __name__ == "__main__":
    uvicorn.run("streaming_sse:app", 
                host="127.0.0.1", 
                port=8000, 
                reload=True)