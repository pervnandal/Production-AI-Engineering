from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import APIKeyHeader
import uvicorn

app = FastAPI()

api_key_header = APIKeyHeader(
    name="X-API-KEY"
)


# Pretend this is our database
#
# API Key       Role
# -------------------------
# free-123      free
# premium-456   premium
# admin-789     admin

users = {
    "free-123": "free",
    "premium-456": "premium",
    "admin-789": "admin"
}

# Authentication
def get_user_role(
    api_key:str = Depends(api_key_header)
):
    role = users.get(api_key)
    
    if role is None:
        raise HTTPException(
            status_code=404,
            detail="Invalid API key"
        )
    
    return role


# Authorization
@app.post("/premium-chat")
async def premium_chat(message:str, role:str= Depends(get_user_role)):
    if role not in ["premium","admin"]:
        raise HTTPException(
            status_code=403,
            detail="Premium Access Required"
        )
    
    return{
        "answer":f"Your Premium AI answer for {message}"
    }


# Main
if __name__ == "__main__":
    uvicorn.run(
        "authorization:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )