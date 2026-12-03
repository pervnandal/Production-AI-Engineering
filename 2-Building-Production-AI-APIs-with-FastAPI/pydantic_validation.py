from fastapi import FastAPI
import uvicorn
from pydantic import BaseModel, Field

app = FastAPI()


class ChatRequest(BaseModel):
    """
    Message:
        must be string
        min chars: 1
        max chars: 2000
    """

    message: str = Field(min_length=1, max_length=2000)

    """
    Temprature:
        must be number
        should be >=0
        should be <=2
        default = 0.7
    """
    temprature: float = Field(default=0.7, ge=0, le=2)

# defining outgoing response structure
class ChatResponse(BaseModel):
    answer: str # AI generated
    model: str # model name

@app.post("/chat",response_model=ChatResponse)
async def chat(request: ChatRequest):
    print(request.message)
    print(request.temprature)
    
    # Fake LLM answer
    answer = f"You asked for {request.message}"
    
    # return validated response
    return ChatResponse(
        answer=answer,
        model="Demo Model"
    )

# main
if __name__ == "__main__":
    uvicorn.run(
        "pydantic_validation:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True
    )