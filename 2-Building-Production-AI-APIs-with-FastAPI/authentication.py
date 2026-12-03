from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import APIKeyHeader
import uvicorn

app = FastAPI()

# HardCoded api key
API_KEY = "lingling"

# tell fastapi that apikey should come from httpheader
#X-api-key: my-secret-key

api_key_header = APIKeyHeader(
    name="X-API-KEY"
)

# Function to verify API key
def verify_api_key(
    api_key: str = Depends(api_key_header)
):
    # check to verify key
    if api_key != API_KEY:
        raise HTTPException(
            status_code=404,
            detail="Invalid API key"
        )
    return api_key

@app.post('/secure-chat')
async def secure_chat(
    message: str,
    api_key: str = Depends(verify_api_key)
):
    return {
        "answer":f"secure AI response for {message}"
    }

# Main
if __name__ == "__main__":
    uvicorn.run(
        "authentication:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )