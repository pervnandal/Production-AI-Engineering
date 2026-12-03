from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import uvicorn
import asyncio, os
from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()

if not os.getenv("GROQ_API_KEY"):
    print("GROQ api key not found.")

app = FastAPI()


# ----------------------------------------
# Simple browser UI for testing WebSocket
# ----------------------------------------

@app.get("/")
async def home():
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>WebSocket AI Chat</title>
        <style>
            #messages li {
                white-space: pre-wrap;
                margin-bottom: 8px;
            }
        </style>
    </head>
    <body>
        <h2>WebSocket AI Chat</h2>

        <input
            id="message"
            type="text"
            placeholder="Enter your message"
            onkeydown="if (event.key === 'Enter') sendMessage()"
        >
        <button onclick="sendMessage()">Send</button>

        <ul id="messages"></ul>

        <script>
            const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
            const socket = new WebSocket(`${protocol}//${window.location.host}/ws/chat`);

            // Track the single active <li> element for the current AI reply
            let currentAIElement = null;
            let isFirstToken = true;

            socket.onopen = function() {
                addMessage("Connected to AI Server!");
            };

            socket.onmessage = function(event) {
                const data = JSON.parse(event.data);

                if (data.type === "start") {
                    // Create ONE <li> for the entire upcoming AI response
                    currentAIElement = document.createElement("li");
                    currentAIElement.textContent = "AI: Thinking...";
                    document.getElementById("messages").appendChild(currentAIElement);
                    isFirstToken = true;

                } else if (data.type === "token") {
                    if (!currentAIElement) {
                        currentAIElement = document.createElement("li");
                        document.getElementById("messages").appendChild(currentAIElement);
                    }

                    // Replace "Thinking..." on the first real token, then append the rest
                    if (isFirstToken) {
                        currentAIElement.textContent = "AI: " + data.content;
                        isFirstToken = false;
                    } else {
                        currentAIElement.textContent += data.content;
                    }

                } else if (data.type === "end") {
                    // Release reference so the next turn creates a new <li>
                    currentAIElement = null;
                    isFirstToken = true;

                } else if (data.type === "error") {
                    if (currentAIElement) {
                        currentAIElement.textContent = "AI Error: " + data.content;
                    } else {
                        addMessage("AI Error: " + data.content);
                    }
                    currentAIElement = null;
                    isFirstToken = true;
                }
            };

            socket.onclose = function() {
                addMessage("Disconnected from server.");
            };

            function sendMessage() {
                const input = document.getElementById("message");
                const message = input.value.trim();

                if (!message || socket.readyState !== WebSocket.OPEN) return;

                socket.send(message);
                addMessage("You: " + message);
                input.value = "";
            }

            function addMessage(text) {
                const li = document.createElement("li");
                li.textContent = text;
                document.getElementById("messages").appendChild(li);
            }
        </script>
    </body>
    </html>
    """)


# websocket let's the convo keeps on going
# without needing to make new http call at each request.

# use websocket as api route
llm = ChatGroq(model="OPENAI/gpt-oss-120b", temperature=0)


@app.websocket("/ws/chat")
async def chat(websocket: WebSocket):

    # step 1: accept the connection from the client
    await websocket.accept()

    # step 2: keep the connection open
    try:
        while True:
            # step 3: receive message from user
            message = await websocket.receive_text()
            
            # Tell the UI to create a single AI message element
            await websocket.send_json({"type": "start"})

            # step 4: tell user that you received the msg
            # await websocket.send_text("Text Received")
            
            try:
                # Stream tokens and skip empty reasoning/metadata chunks
                async for chunk in llm.astream(message):
                    if chunk.content:
                        await asyncio.sleep(0.01)
                        await websocket.send_json({
                            "type":"token",
                            "content": chunk.content
                        })
            except Exception as e:
                await websocket.send_json({"type": "error", "content": str(e)})
                continue
            
            # Signal that the response is finished
            await websocket.send_json({"type": "end"})

            # # pretend our AI is thinking
            # await asyncio.sleep(1)

            # # step 5: send progress update
            # await websocket.send_text("AI is thinking...")
            # # await asyncio.sleep(2)

            # step 6: send the final answer
            # await websocket.send_text(f"AI answer for: {message}\n\n")
            # async for chunk in llm.astream(message):
            #     await websocket.send_text(chunk.content)
    
    except WebSocketDisconnect:
        print("Client Disconnected")
        

# main
if __name__ == "__main__":
    uvicorn.run(
        "websocket_demo:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True
    )