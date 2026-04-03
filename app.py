import streamlit as st
import os
import json
import re
from datetime import datetime
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage

# Local Modules
from src.graph import build_graph
from src.auth import login_user, signup_user
from src.database import get_supabase_client, save_session_db, load_sessions_db, delete_session_db, log_event
from src.ui import LANG_STRINGS, inject_custom_css, st_mermaid, st_hotkeys, st_scroll_focus, is_ok
from streamlit_cookies_manager import EncryptedCookieManager

# --- Setup ---
load_dotenv(override=True)
st.set_page_config(page_title="The Prompt Architect", page_icon="🏗️", layout="wide")

# Cookie Manager (Must be defined early)
cookies = EncryptedCookieManager(password=os.getenv("SUPABASE_ANON_KEY", "default_secret_pass"))
if not cookies.ready(): st.stop()

inject_custom_css()
st_hotkeys()

supabase = get_supabase_client()

def init_state():
    if "user" not in st.session_state:
        # 1. Try to recover from Cookie
        saved_session = cookies.get("user_session")
        if saved_session:
            try:
                # Convert string back to dict
                st.session_state.user = json.loads(saved_session)
            except: st.session_state.user = None
        else:
            st.session_state.user = None
            
    if "language" not in st.session_state: st.session_state.language = "th"
    if "current_session_id" not in st.session_state: st.session_state.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    if "messages" not in st.session_state: st.session_state.messages = []
    if "checklist" not in st.session_state: st.session_state.checklist = {k: None for k in ["project_name", "core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations", "confirmed"]}
    if "is_complete" not in st.session_state: st.session_state.is_complete = False
    if "final_prompt" not in st.session_state: st.session_state.final_prompt = ""
    if "thai_summary" not in st.session_state: st.session_state.thai_summary = ""
    if "scroll_counter" not in st.session_state: st.session_state.scroll_counter = 0
    if "graph" not in st.session_state: st.session_state.graph = build_graph()

def handle_input(text):
    if not text: return
    st.session_state.messages.append(HumanMessage(content=text))
    # Helper to get current user ID
    curr_user = st.session_state.user
    uid = curr_user["user"]["id"] if isinstance(curr_user, dict) else curr_user.user.id
    uemail = curr_user["user"]["email"] if isinstance(curr_user, dict) else curr_user.user.email

    with st.spinner("Thinking..."):
        state = {"messages": st.session_state.messages, "checklist": st.session_state.checklist, "is_complete": st.session_state.is_complete, "final_prompt": "", "thai_summary": "", "language": st.session_state.language}
        result = st.session_state.graph.invoke(state)
        st.session_state.messages, st.session_state.checklist = result.get("messages", st.session_state.messages), result.get("checklist", st.session_state.checklist)
        st.session_state.is_complete, st.session_state.final_prompt = result.get("is_complete", False), result.get("final_prompt", "")
        st.session_state.thai_summary = result.get("thai_summary", "")
        if st.session_state.is_complete: 
            st.session_state.show_balloons = True
            log_event(supabase, uemail, "COMPLETED", 
                      project_name=st.session_state.checklist.get("project_name"),
                      payload={"checklist": st.session_state.checklist, "final_prompt": st.session_state.final_prompt})
        
        st.session_state.scroll_counter += 1
        save_session_db(supabase, uid, st.session_state.current_session_id, {"messages": serialize_msgs(st.session_state.messages), "checklist": st.session_state.checklist, "is_complete": st.session_state.is_complete, "final_prompt": st.session_state.final_prompt, "thai_summary": st.session_state.thai_summary})
        st.rerun()

init_state()

# --- 1. Auth Page ---
if not st.session_state.user:
    st.markdown('<br><br>', unsafe_allow_html=True)
    
    # Use standard container with border for the "Card" look
    with st.container(border=True):
        st.markdown("""
            <div class="auth-header">
                <h1>🏗️ The Architect</h1>
                <p>Master Prompt Designer</p>
            </div>
        """, unsafe_allow_html=True)
        
        t1, t2 = st.tabs([LANG_STRINGS[st.session_state.language]["login_tab"], LANG_STRINGS[st.session_state.language]["signup_tab"]])
        
        with t1:
            with st.form("login_form", clear_on_submit=False):
                e = st.text_input("Email", placeholder="name@example.com")
                p = st.text_input("Password", type="password", placeholder="••••••••")
                if st.form_submit_button("Login"):
                    res = login_user(supabase, e, p)
                    if res: 
                        st.session_state.user = res
                        # Save to Cookie (Serialize to JSON string)
                        cookies["user_session"] = json.dumps({"user": {"id": res.user.id, "email": res.user.email}, "access_token": res.session.access_token})
                        cookies.save()
                        log_event(supabase, e, "LOGIN")
                        st.rerun()
        
        with t2:
            with st.form("signup_form", clear_on_submit=False):
                e = st.text_input("Email", placeholder="name@example.com")
                p = st.text_input("Password", type="password", placeholder="Create a password")
                if st.form_submit_button("Register"):
                    res = signup_user(supabase, e, p)
                    if res: st.success("Check your email!"); st.session_state.user = res; st.rerun()
    st.stop()

# --- 2. Sidebar (History & Settings) ---
with st.sidebar:
    curr_user = st.session_state.user
    uid = curr_user["user"]["id"] if isinstance(curr_user, dict) else curr_user.user.id
    uemail = curr_user["user"]["email"] if isinstance(curr_user, dict) else curr_user.user.email
    
    st.write(f"User: **{uemail}**")
    if st.button(LANG_STRINGS[st.session_state.language]["logout"], use_container_width=True):
        st.session_state.user = None
        if "user_session" in cookies:
            del cookies["user_session"]
            cookies.save()
        st.rerun()
    st.divider()
    lang = st.radio("Lang", options=["th", "en"], format_func=lambda x: "🇹🇭 ไทย" if x == "th" else "🇺🇸 EN", index=0 if st.session_state.language == "th" else 1, horizontal=True)
    if lang != st.session_state.language: st.session_state.language = lang; st.rerun()
    
    st.subheader(LANG_STRINGS[st.session_state.language]["history_title"])
    if st.button(LANG_STRINGS[st.session_state.language]["new_project"], use_container_width=True):
        st.session_state.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.session_state.messages, st.session_state.is_complete = [], False
        st.session_state.checklist = {k: None for k in ["project_name", "core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations", "confirmed"]}
        st.rerun()
    
    sessions = load_sessions_db(supabase, uid)
    for sid, data in sessions.items():
        c1, c2 = st.columns([4, 1])
        name = data.get("project_name") or f"Project {sid}"
        if c1.button(f"📄 {name[:15]}", key=f"l_{sid}", use_container_width=True):
            st.session_state.current_session_id, st.session_state.messages = sid, deserialize_msgs(data.get("messages", []))
            st.session_state.checklist, st.session_state.is_complete = data.get("checklist", {}), data.get("is_complete", False)
            st.session_state.final_prompt, st.session_state.thai_summary = data.get("final_prompt", ""), data.get("thai_summary", "")
            st.session_state.scroll_counter += 1; st.rerun()
        if c2.button("🗑️", key=f"d_{sid}"): delete_session_db(supabase, sid); st.rerun()

# --- 3. Main UI ---
st.title(LANG_STRINGS[st.session_state.language]["title"])
st.caption(LANG_STRINGS[st.session_state.language]["subtitle"])

with st.expander(LANG_STRINGS[st.session_state.language]["progress_title"], expanded=True):
    labels = LANG_STRINGS[st.session_state.language]["checklist_labels"]
    r1_c1, r1_c2 = st.columns(2)
    for k, col in zip(["core_objective", "target_user_flow"], [r1_c1, r1_c2]):
        val = st.session_state.checklist.get(k); status = "✅" if is_ok(val) else "❌"
        with col: st.markdown(f"**{status} {labels[k]}**"); st.caption(val) if is_ok(val) else None
    r2_c1, r2_c2, r2_c3 = st.columns(3)
    for k, col in zip(["tech_stack", "design_concept", "external_integrations"], [r2_c1, r2_c2, r2_c3]):
        val = st.session_state.checklist.get(k); status = "✅" if is_ok(val) else "❌"
        with col: st.markdown(f"**{status} {labels[k]}**"); st.caption(val) if is_ok(val) else None

# Chat Loop
for i, msg in enumerate(st.session_state.messages):
    is_last = (i == len(st.session_state.messages) - 1)
    if isinstance(msg, AIMessage):
        lines = msg.content.split("\n")
        for line in lines:
            if "[INFO]" in line: st.info(line.replace("[INFO]", "").strip())
            elif "[QUESTION]" in line: st.markdown(f"#### {line.replace('[QUESTION]', '').strip()}")
        bubble = []
        for line in lines:
            if not any(tag in line for tag in ["[INFO]", "[QUESTION]"]):
                if "[C" in line and (not is_last or st.session_state.is_complete): bubble.append(line.replace("[C1]", "• [1]").replace("[C2]", "• [2]").replace("[C3]", "• [3]").replace("[C4]", "• [4]"))
                elif line.strip(): bubble.append(line)
        if bubble: st.markdown(f'<div class="ai-container"><div class="chat-bubble ai-bubble">{"<br>".join(bubble)}</div></div>', unsafe_allow_html=True)
    else: st.markdown(f'<div class="user-container"><div class="chat-bubble user-bubble">{msg.content}</div></div>', unsafe_allow_html=True)

# Input Area
choices_to_show = []
if st.session_state.messages and isinstance(st.session_state.messages[-1], AIMessage):
    matches = re.findall(r"\[C?(\d+)\]\s*(.+)", st.session_state.messages[-1].content)
    for num, text in matches: choices_to_show.append((num, text.strip()))

if not st.session_state.is_complete:
    has_choices = len(choices_to_show) > 0
    if has_choices:
        for num, text in choices_to_show:
            if st.button(f"[{num}] {text}", use_container_width=True): handle_input(num)
        if st.button(LANG_STRINGS[st.session_state.language]["advice_button"], type="primary", use_container_width=True): handle_input("ขอคำแนะนำเพิ่มเติม")
    
    # Dynamic Placeholder
    cur_key = "default"
    for k in ["core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations"]:
        if not is_ok(st.session_state.checklist.get(k)): cur_key = k; break
    ph = LANG_STRINGS[st.session_state.language]["placeholders"].get(cur_key, LANG_STRINGS[st.session_state.language]["placeholders"]["default"])
    if has_choices: ph += LANG_STRINGS[st.session_state.language]["guide_choices"] + LANG_STRINGS[st.session_state.language]["guide_advice"]
    if prompt := st.chat_input(ph): handle_input(prompt)

if st.session_state.is_complete:
    if st.session_state.get("show_balloons"): st.balloons(); st.session_state.show_balloons = False
    st.markdown('<div id="scroll-to-completed"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f"<h2 style='text-align:center; color:#00CC00;'>✨ COMPLETED ✨</h2>", unsafe_allow_html=True)
        st.markdown(f"### {st.session_state.checklist.get('project_name')}"); st.success(st.session_state.thai_summary)
        c1, c2 = st.columns([1, 1])
        with c1:
            st.markdown("### 📄 Master Prompt"); st.code(st.session_state.final_prompt, language="markdown")
        with c2:
            st.markdown("### 🏗️ Visualization")
            def cln(t): return str(t).replace('"', '').replace("'", "").replace("\n", " ") if t else "N/A"
            mermaid = f'graph TD\nNAME["🚀 {cln(st.session_state.checklist.get("project_name"))}"]\nOBJ["🎯 {cln(st.session_state.checklist.get("core_objective"))}"]\nUSER["👥 {cln(st.session_state.checklist.get("target_user_flow"))}"]\nTECH["💻 {cln(st.session_state.checklist.get("tech_stack"))}"]\nDESIGN["🎨 {cln(st.session_state.checklist.get("design_concept"))}"]\nINTEG["🔌 {cln(st.session_state.checklist.get("external_integrations"))}"]\nNAME --> OBJ\nOBJ --> USER\nUSER --> TECH\nTECH --> DESIGN\nDESIGN --> INTEG\nstyle NAME fill:#f96,style OBJ fill:#f9f,style USER fill:#bbf,style TECH fill:#bfb,style DESIGN fill:#fbf,style INTEG fill:#eee'
            st_mermaid(mermaid)

st_scroll_focus(st.session_state.scroll_counter, st.session_state.is_complete)
