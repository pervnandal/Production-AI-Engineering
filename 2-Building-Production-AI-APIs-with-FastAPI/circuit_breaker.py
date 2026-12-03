import random
import time
import uvicorn

from fastapi import FastAPI, HTTPException


app = FastAPI(
    title="Circuit Breaker Demo API",
    description="Simple FastAPI circuit breaker example",
    version="1.0.0"
)


# --------------------------------------------------
# Circuit Breaker State
# --------------------------------------------------

# Count consecutive failures
failure_count = 0


# Remember when circuit opened
circuit_opened_at = None


# Open circuit after 3 consecutive failures
FAILURE_THRESHOLD = 3


# Wait 10 seconds before allowing
# another test request
RECOVERY_TIME = 10


# --------------------------------------------------
# Fake LLM
# --------------------------------------------------

async def fake_llm():

    # Generate random number
    # between 0 and 1
    random_number = random.random()

    print(
        f"Random number: {random_number}"
    )


    # Simulate 70% chance of failure
    if random_number < 0.7:

        raise Exception(
            "Temporary LLM service error"
        )


    # Simulate successful LLM response
    return "AI generated the answer."


# --------------------------------------------------
# Circuit Breaker Function
# --------------------------------------------------

async def call_llm_with_circuit_breaker():

    global failure_count
    global circuit_opened_at


    # --------------------------------------------------
    # STEP 1:
    # Check whether the circuit is OPEN
    # --------------------------------------------------

    if circuit_opened_at is not None:

        # Calculate how long
        # the circuit has been open
        elapsed_time = (
            time.time()
            - circuit_opened_at
        )


        # Recovery time is not finished
        if elapsed_time < RECOVERY_TIME:

            # Calculate remaining time
            remaining_time = (
                RECOVERY_TIME
                - elapsed_time
            )

            print(
                "Circuit is OPEN."
            )

            # Do NOT call the LLM
            raise Exception(
                f"Circuit is OPEN. "
                f"Try again after "
                f"{remaining_time:.1f} seconds."
            )


        # --------------------------------------------------
        # Recovery time has finished
        # --------------------------------------------------

        print(
            "Recovery time finished."
        )

        print(
            "Testing LLM service again..."
        )


        # Allow one test request
        #
        # This is conceptually similar
        # to HALF-OPEN state
        circuit_opened_at = None

        failure_count = 0


    # --------------------------------------------------
    # STEP 2:
    # Try calling external LLM service
    # --------------------------------------------------

    try:

        print(
            "Calling LLM..."
        )


        result = await fake_llm()


        # ----------------------------------------------
        # SUCCESS
        # ----------------------------------------------

        print(
            "LLM call successful."
        )


        # Reset failure counter
        failure_count = 0


        # Make sure circuit is closed
        circuit_opened_at = None


        return result


    # --------------------------------------------------
    # STEP 3:
    # Handle LLM failure
    # --------------------------------------------------

    except Exception as error:

        # Increase failure counter
        failure_count += 1


        print(
            f"LLM call failed."
        )

        print(
            f"Failure count: "
            f"{failure_count}"
        )


        # ----------------------------------------------
        # Open circuit after threshold
        # ----------------------------------------------

        if (
            failure_count
            >= FAILURE_THRESHOLD
        ):

            circuit_opened_at = time.time()


            print(
                "Failure threshold reached."
            )

            print(
                "Circuit is now OPEN."
            )


        # Re-raise original error
        raise error


# --------------------------------------------------
# Home Route
# --------------------------------------------------

@app.get("/")
async def home():

    return {
        "message":
        "Circuit Breaker Demo API is running",

        "test_endpoint":
        "/generate",

        "status_endpoint":
        "/circuit-status"
    }


# --------------------------------------------------
# AI Route
# --------------------------------------------------

@app.get("/generate")
async def generate():

    try:

        # Call LLM through
        # circuit breaker protection
        result = (
            await call_llm_with_circuit_breaker()
        )


        return {
            "status": "success",
            "answer": result
        }


    except Exception as error:

        # Circuit is currently OPEN
        if circuit_opened_at is not None:

            raise HTTPException(
                status_code=503,
                detail=str(error)
            )


        # Normal LLM failure
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# --------------------------------------------------
# Circuit Status Route
# --------------------------------------------------

@app.get("/circuit-status")
async def circuit_status():

    # Circuit is OPEN
    if circuit_opened_at is not None:

        elapsed_time = (
            time.time()
            - circuit_opened_at
        )

        remaining_time = max(
            0,
            RECOVERY_TIME - elapsed_time
        )


        return {
            "circuit": "OPEN",
            "failure_count":
            failure_count,
            "recovery_in_seconds":
            round(remaining_time, 2)
        }


    # Circuit is CLOSED
    return {
        "circuit": "CLOSED",
        "failure_count":
        failure_count
    }


# --------------------------------------------------
# Optional Reset Route
# --------------------------------------------------

@app.post("/reset-circuit")
async def reset_circuit():

    global failure_count
    global circuit_opened_at


    failure_count = 0
    circuit_opened_at = None


    return {
        "message":
        "Circuit breaker reset successfully",

        "circuit":
        "CLOSED"
    }


# --------------------------------------------------
# Run Application
# --------------------------------------------------

if __name__ == "__main__":

    uvicorn.run(
        "circuit_breaker:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )