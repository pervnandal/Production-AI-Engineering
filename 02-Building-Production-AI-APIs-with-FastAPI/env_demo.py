from fastapi import FastAPI
from config import settings
import uvicorn

app = FastAPI(title="Env Demo")


@app.get("/config")
async def show_config():
    return {
        "app": settings.app_name,
        "environment": settings.environment,
        "model": settings.llm_model,
    }

# Main
if __name__ == "__main__":
    uvicorn.run(
        "env_demo:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )