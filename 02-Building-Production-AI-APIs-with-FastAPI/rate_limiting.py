import time

from fastapi import FastAPI, HTTPException
import uvicorn

app = FastAPI()


# Store request timestamps
#
# Example:
# {
#     "user1": [100.2, 105.3, 110.4]
# }

request_history = {}


def check_rate_limit(
    user_id: str,  # user id
    limit: int = 5,  # max requests
    window: int = 60,  # within 60 secs
):
    # current timestamp
    current_time = time.time()

    # creating user
    if user_id not in request_history:
        request_history[user_id] = []

    # removing requests older than window time
    request_history[user_id] = [
        timestamp
        for timestamp in request_history[user_id]
        if (current_time - timestamp) < window
    ]

    # Count recent requests
    request_count = len(request_history[user_id])

    # check limit
    if request_count >= limit:
        return False

    # record current request
    request_history[user_id].append(current_time)

    return True

@app.post('/limited')
async def allowed(user_id: str):
    # check user limit reached
    allowed = check_rate_limit(user_id)
    
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests"
        )
    
    return {
        "message":"Request Accepted"
    }

# Main
if __name__ == "__main__":
    uvicorn.run(
        "rate_limiting:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )