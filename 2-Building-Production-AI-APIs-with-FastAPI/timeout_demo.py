import asyncio
from fastapi import FastAPI, HTTPException
import uvicorn

app = FastAPI()

async def fake_llm():
    await asyncio.sleep(10)
    return "AI response"

@app.get('/timeout-example')
async def timeout_example():
    try:
        result = await asyncio.wait_for(
            fake_llm(),
            timeout=5
        )
        
        return {"answer":result}
    
    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="LLM request timed out"
        )


# Main
if __name__ == "__main__":
    uvicorn.run(
        "timeout_demo:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )