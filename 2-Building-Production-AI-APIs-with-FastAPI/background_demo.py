from fastapi import FastAPI, BackgroundTasks
import uvicorn

app = FastAPI()

# Function to save logs
def save_log(message: str):
    with open("chat_log.txt",'a',encoding='utf-8') as file:
        file.write(message+"\n")

@app.post("/chat")
async def chat(message:str, background_tasks:BackgroundTasks):
    answer = f"LLM response for: {message}"
    
    # background tasks
    background_tasks.add_task(
        save_log,
        message
    )
    
    return{"answer":answer}

# Main
if __name__ == "__main__":
    uvicorn.run("background_demo:app", 
                host="127.0.0.1", 
                port=8000, 
                reload=True)
