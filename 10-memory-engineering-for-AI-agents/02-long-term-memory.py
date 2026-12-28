import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FILE = BASE_DIR/"user_memories.json"

def load():
    return json.loads(FILE.read_text()) if FILE.exists() else {}

def save_memory(user_id, key, value):
    data = load()
    data.setdefault(user_id, {})[key] = value
    FILE.write_text(json.dumps(data, indent=2))

def get_memories(user_id):
    return load().get(user_id, {})

save_memory("user_101", "preferred_language", "Python")
save_memory("user_101", "preferred_framework", "FastAPI")
print(json.dumps(get_memories("user_101"), indent=2))
