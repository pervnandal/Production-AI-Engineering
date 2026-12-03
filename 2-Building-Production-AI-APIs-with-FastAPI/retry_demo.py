import asyncio
import random
import uvicorn

from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="LLM Retry Demo API",
    description="Simple example showing retry logic for temporary LLM failures",
    version="1.0.0",
)

# --------------------------------------------------
# Fake LLM Function
# --------------------------------------------------


async def fake_llm():

    # Generate a random number
    # between 0 and 1
    random_number = random.random()

    print(f"Random number: {random_number}")

    # Simulate temporary LLM failure
    #
    # 70% chance of failure
    if random_number < 0.7:

        raise Exception("Temporary LLM error")

    # 30% chance of success
    return "AI generated the answer."


# Retry Function
async def call_llm_with_retry():
    max_attempts = 3

    # attempt values:
    #
    # 1
    # 2
    # 3
    for attempt in range(1, max_attempts + 1):
        try:
            print(f"Calling LLM. " f"Attempt: {attempt}")

            # Try calling the LLM
            result = await fake_llm()

            # If successful,
            # return the result immediately
            print("LLM call successful!")

            return result

        except Exception as error:
            print(f"Attempt {attempt} failed: " f"{error}")

            # If this was the final attempt,
            # stop retrying
            if attempt == max_attempts:
                print("All retry attempts failed.")
                raise

            # Wait before trying again
            print("Waiting 2 seconds before retrying...")

            await asyncio.sleep(2)


# --------------------------------------------------
# LLM Route
# --------------------------------------------------


@app.get("/generate")
async def generate():
    try:
        # Call our retry function
        result = await call_llm_with_retry()

        # If successful
        return {"status": "success", "answer": result}

    except Exception as error:
        # If all 3 attempts fail,
        # return an HTTP error
        raise HTTPException(
            status_code=503,
            detail=("LLM service temporarily unavailable after 3 attempts."),
        )


# --------------------------------------------------
# Run Application
# --------------------------------------------------

if __name__ == "__main__":
    uvicorn.run(
        "retry_demo:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True
    )
