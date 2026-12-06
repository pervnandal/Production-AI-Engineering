from fastapi import FastAPI
import time, uvicorn

app = FastAPI()


@app.get("/sync")
def synchorous_example():
    print("Task Started")

    time.sleep(5)

    print("Task Completed")

    return {"message": "Sync task done"}


# Main
if __name__ == "__main__":
    uvicorn.run("synchronous_demo:app", host="127.0.0.1", port=8000, reload=True)
