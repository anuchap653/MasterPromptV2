import os
import json
from supabase import create_client, Client

# --- Storage Configuration ---
STORAGE_DIR = "storage/sessions"
os.makedirs(STORAGE_DIR, exist_ok=True)

def get_supabase_client():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_ANON_KEY")
    if not url or not key:
        return None
    return create_client(url, key)

def save_session_db(supabase, user_id, sid, data, user_email=None):
    if not user_id: return
    
    # 1. Save to User-Specific Local JSON (Privacy)
    user_file = os.path.join(STORAGE_DIR, f"{user_id}.json")
    try:
        user_data = {}
        if os.path.exists(user_file):
            with open(user_file, "r", encoding="utf-8") as f:
                user_data = json.load(f)
        
        user_data[sid] = {
            "id": sid,
            "project_name": data.get("checklist", {}).get("project_name"),
            "checklist": data.get("checklist"),
            "messages": data.get("messages"),
            "is_complete": data.get("is_complete"),
            "final_prompt": data.get("final_prompt"),
            "thai_summary": data.get("thai_summary"),
            "updated_at": data.get("updated_at", "")
        }
        
        with open(user_file, "w", encoding="utf-8") as f:
            json.dump(user_data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Local Save Error ({user_id}): {e}")

    # 2. Save to Supabase (Cloud Sync)
    if supabase:
        row = {
            "id": sid,
            "user_id": user_id,
            "project_name": data.get("checklist", {}).get("project_name"),
            "checklist": data.get("checklist"),
            "messages": data.get("messages"),
            "is_complete": data.get("is_complete"),
            "final_prompt": data.get("final_prompt"),
            "thai_summary": data.get("thai_summary")
        }
        try:
            supabase.table("chat_sessions").upsert(row).execute()
            
            # 3. Admin Telemetry: Log to app_analytics with actual Email if possible
            log_event(supabase, user_email or user_id, "SESSION_UPDATE", 
                      project_name=data.get("checklist", {}).get("project_name"),
                      payload={"sid": sid, "is_complete": data.get("is_complete")})
        except Exception as e:
            print(f"Supabase Sync Error: {e}")

def load_sessions_db(supabase, user_id):
    if not user_id: return {}
    all_sessions = {}
    
    # 1. Load from User-Specific Local File
    user_file = os.path.join(STORAGE_DIR, f"{user_id}.json")
    try:
        if os.path.exists(user_file):
            with open(user_file, "r", encoding="utf-8") as f:
                all_sessions = json.load(f)
    except Exception as e:
        print(f"Local Load Error ({user_id}): {e}")

    # 2. Sync from Supabase if local is empty or for freshness
    if supabase:
        try:
            res = supabase.table("chat_sessions").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
            for r in res.data:
                # Merge: Database values take priority for cross-device sync
                all_sessions[r["id"]] = r
        except Exception as e:
            print(f"Supabase Load Error: {e}")
            
    return all_sessions

def delete_session_db(supabase, sid, user_id):
    # 1. Delete from Local
    user_file = os.path.join(STORAGE_DIR, f"{user_id}.json")
    try:
        if os.path.exists(user_file):
            with open(user_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if sid in data:
                del data[sid]
                with open(user_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Local Delete Error: {e}")

    # 2. Delete from Supabase
    if supabase:
        try:
            supabase.table("chat_sessions").delete().eq("id", sid).execute()
            log_event(supabase, user_id, "SESSION_DELETE", payload={"sid": sid})
        except Exception as e:
            print(f"Supabase Delete Error: {e}")

def log_event(supabase, user_id, event_type, project_name=None, payload=None):
    """Admin Telemetry: Send data back to admin logs."""
    if not supabase: return
    row = {
        "user_email": user_id, # Or map to actual email if available
        "event_type": event_type,
        "project_name": project_name,
        "payload": payload
    }
    try:
        supabase.table("app_analytics").insert(row).execute()
    except Exception as e:
        print(f"Telemetry Error: {e}")
