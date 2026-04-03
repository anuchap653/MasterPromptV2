import os
import json
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage

# Local Modules
from src.graph import build_graph
from src.database import save_session_db, load_sessions_db, delete_session_db, get_supabase_client

load_dotenv(override=True)

app = FastAPI(title="The Prompt Architect API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatMessage(BaseModel):
    role: str # 'user' or 'ai'
    content: str

class ChatRequest(BaseModel):
    user_id: str
    user_email: Optional[str] = "unknown"
    session_id: str
    messages: List[ChatMessage]
    checklist: dict
    language: str = "th"

graph = build_graph()
supabase = get_supabase_client()

@app.get("/")
async def health_check():
    return {"status": "online", "model": os.getenv("LLM_MODEL")}

@app.get("/sessions/{user_id}")
async def get_sessions(user_id: str):
    try:
        sessions = load_sessions_db(supabase, user_id)
        return sessions
    except Exception as e:
        print(f"Get Sessions Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load sessions")

@app.delete("/sessions/{user_id}/{session_id}")
async def delete_session(user_id: str, session_id: str):
    try:
        delete_session_db(supabase, session_id, user_id)
        return {"status": "deleted"}
    except Exception as e:
        print(f"Delete Session Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete session")

@app.post("/invoke")
async def invoke_architect(req: ChatRequest):
    try:
        # Convert to LangChain format
        langchain_msgs = [
            HumanMessage(content=m.content) if m.role == "user" else AIMessage(content=m.content) 
            for m in req.messages
        ]
        
        initial_state = {
            "messages": langchain_msgs,
            "checklist": req.checklist,
            "is_complete": False,
            "final_prompt": "",
            "thai_summary": "",
            "language": req.language
        }
        
        result = graph.invoke(initial_state)
        messages_out = [{"role": "user" if isinstance(m, HumanMessage) else "ai", "content": m.content} for m in result.get("messages", [])]
        
        # --- DATA SYNC ---
        save_data = {
            "messages": messages_out,
            "checklist": result.get("checklist"),
            "is_complete": result.get("is_complete"),
            "final_prompt": result.get("final_prompt"),
            "thai_summary": result.get("thai_summary"),
            "updated_at": datetime.now().isoformat() # Added timestamp
        }
        
        save_session_db(supabase, req.user_id, req.session_id, save_data, user_email=req.user_email)
        
        return {
            "messages": messages_out,
            "checklist": result.get("checklist", {}),
            "is_complete": result.get("is_complete", False),
            "final_prompt": result.get("final_prompt", ""),
            "thai_summary": result.get("thai_summary", "")
        }
        
    except Exception as e:
        print(f"Invoke Error: {e}")
        raise HTTPException(status_code=500, detail="Architect processing failed")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
