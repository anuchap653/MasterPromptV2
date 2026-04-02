import streamlit as st
import streamlit.components.v1 as components
import os
import json
import time
from datetime import datetime
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage
from src.graph import build_graph

# --- Configuration & Environment ---
load_dotenv()
st.set_page_config(page_title="The Prompt Architect", page_icon="🏗️", layout="wide")

# --- Custom CSS for Clean UI ---
st.markdown("""
    <style>
    .stMainBlockContainer { padding-top: 2rem !important; }
    [data-testid="stVerticalBlock"] { gap: 1rem !important; }
    div.stButton > button {
        text-align: left !important;
        justify-content: flex-start !important;
        padding-left: 20px !important;
        height: auto !important;
        min-height: 45px !important;
        width: 100% !important;
        display: flex !important;
        margin-bottom: 5px !important;
    }
    div.stButton > button [data-testid="stMarkdownContainer"] { text-align: left !important; width: 100% !important; }
    div.stButton > button [data-testid="stMarkdownContainer"] p { text-align: left !important; margin: 0 !important; }
    div.stButton > button > div { text-align: left !important; width: 100% !important; justify-content: flex-start !important; }
    .chat-bubble { padding: 12px 18px; margin-bottom: 8px; display: inline-block; max-width: 80%; line-height: 1.6; font-size: 0.95rem; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
    .user-bubble { background-color: #007AFF; color: #FFFFFF !important; border-radius: 18px 18px 4px 18px; text-align: left; }
    .ai-bubble { background-color: #E9E9EB; color: #1C1C1E; border-radius: 18px 18px 18px 4px; text-align: left; border: 1px solid #D1D1D6; }
    .user-container { display: flex; justify-content: flex-end; margin-bottom: 15px; padding-right: 5px; }
    .ai-container { display: flex; justify-content: flex-start; margin-bottom: 15px; padding-left: 5px; }
    [data-testid="stChatMessage"]:has(.user-msg-marker) { flex-direction: row-reverse !important; }
    [data-testid="stChatMessage"]:has(.user-msg-marker) div { width: fit-content !important; margin-left: auto !important; }
    [data-testid="stChatMessageContent"] { background-color: transparent !important; border: none !important; padding: 0 !important; display: block !important; }
    [data-testid="stMarkdownContainer"] p { margin-bottom: 0 !important; }
    .stAlert { margin-bottom: 15px !important; }
    [data-testid="stExpander"] { margin-bottom: 20px !important; }
    </style>
""", unsafe_allow_html=True)

# --- Helper Functions ---
def is_ok(v):
    if v is None: return False
    if isinstance(v, bool): return v
    s = str(v).lower().strip()
    return s not in ["", "none", "null", "n/a", "pending", "false"] and len(s) >= 2

# --- UI Components ---
def st_mermaid(code: str):
    components.html(f"""<div class="mermaid" style="background-color: white; padding: 20px; border-radius: 12px; border: 1px solid #e5e7eb; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);">{code}</div><script type="module">import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';mermaid.initialize({{startOnLoad: true, theme: 'neutral', flowchart: {{ curve: 'basis', padding: 30, nodeSpacing: 50, rankSpacing: 50, htmlLabels: true }}, themeVariables: {{ 'fontFamily': 'ui-sans-serif, system-ui, sans-serif', 'fontSize': '14px', 'primaryColor': '#ffffff', 'nodeBorder': '#d1d5db', 'mainBkg': '#ffffff', 'lineColor': '#94a3b8', 'textColor': '#1e293b' }}}});</script>""", height=500, scrolling=True)

def st_hotkeys():
    components.html("""<script>const doc = window.parent.document;doc.addEventListener('keydown', function(e) {if (['input', 'textarea'].includes(doc.activeElement.tagName.toLowerCase())) return;const key = e.key.toLowerCase();if (['1', '2', '3', '4', 'a'].includes(key)) {const buttons = doc.querySelectorAll('button');for (let btn of buttons) {const tag = '[' + key.toUpperCase() + ']';if (btn.innerText.toUpperCase().startsWith(tag)) { btn.click(); break; }}}});</script>""", height=0)

# --- Session & State ---
HISTORY_FILE = "chat_sessions.json"
def load_sessions():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except: return {}
    return {}
def save_session(sid, data):
    sessions = load_sessions(); sessions[sid] = data
    with open(HISTORY_FILE, "w", encoding="utf-8") as f: json.dump(sessions, f, ensure_ascii=False, indent=2)
def delete_session(sid):
    sessions = load_sessions()
    if sid in sessions:
        del sessions[sid]
        with open(HISTORY_FILE, "w", encoding="utf-8") as f: json.dump(sessions, f, ensure_ascii=False, indent=2)

def serialize_msgs(msgs): return [{"role": "user" if isinstance(m, HumanMessage) else "ai", "content": m.content} for m in msgs]
def deserialize_msgs(data): return [HumanMessage(content=m["content"]) if m["role"] == "user" else AIMessage(content=m["content"]) for m in data]

LANG_STRINGS = {
    "th": {
        "title": "The Prompt Architect", "subtitle": "สถาปนิกออกแบบ Master Prompt",
        "progress_title": "🏗️ ความคืบหน้า", "history_title": "🕒 ประวัติ", "new_project": "+ ใหม่",
        "checklist_labels": {"project_name": "🚀 ชื่อโปรเจกต์", "core_objective": "🎯 วัตถุประสงค์หลัก", "target_user_flow": "👥 กลุ่มเป้าหมาย", "tech_stack": "💻 เทคโนโลยีที่ใช้", "design_concept": "🎨 การออกแบบ & UI", "external_integrations": "🔌 การเชื่อมต่อภายนอก"},
        "edit_mode": "📝 แก้ไขเอง", "reset_button": "ล้างแชท", "thinking": "สถาปนิกกำลังคิด...",
        "advice_button": "[A] 💡 ขอคำแนะนำ (Advice)", "lang_select": "ภาษา", "download": "📥 ดาวน์โหลด .md", "next": "**คำแนะนำ:** นำไปใช้ใน Cursor/Windsurf",
        "guide_choices": " หรือกด [1-4]", "guide_advice": " หรือกด [A]",
        "placeholders": {
            "project_name": "✨ ชื่อโปรเจกต์จะถูกสร้างอัตโนมัติ...",
            "core_objective": "🎯 ระบุวัตถุประสงค์...",
            "target_user_flow": "👥 อธิบายกลุ่มผู้ใช้...",
            "tech_stack": "💻 เลือกเทคโนโลยี...",
            "design_concept": "🎨 ระบุสไตล์ UI...",
            "external_integrations": "🔌 ระบุการเชื่อมต่อ...",
            "default": "⌨️ พิมพ์คำถามหรือคำอธิบายของคุณ..."
        }
    },
    "en": {
        "title": "The Prompt Architect", "subtitle": "Master Prompt Designer",
        "progress_title": "🏗️ Progress", "history_title": "🕒 History", "new_project": "+ New",
        "checklist_labels": {"project_name": "🚀 Project Name", "core_objective": "🎯 Core Objective", "target_user_flow": "👥 User Flow", "tech_stack": "💻 Tech Stack", "design_concept": "🎨 Design Concept", "external_integrations": "🔌 Integrations"},
        "edit_mode": "📝 Manual Edit", "reset_button": "Reset", "thinking": "Thinking...",
        "advice_button": "[A] 💡 Ask Advice", "lang_select": "Language", "download": "📥 Download .md", "next": "**Next:** Use in Cursor/Windsurf",
        "guide_choices": " or press [1-4]", "guide_advice": " or press [A]",
        "placeholders": {
            "project_name": "✨ Project name will be auto-generated...",
            "core_objective": "🎯 Describe objective...",
            "target_user_flow": "👥 Describe users...",
            "tech_stack": "💻 Choose tech...",
            "design_concept": "🎨 Describe UI style...",
            "external_integrations": "🔌 Any APIs?...",
            "default": "⌨️ Type your question or description..."
        }
    }
}

def init_state():
    if "language" not in st.session_state: st.session_state.language = "th"
    if "current_session_id" not in st.session_state: st.session_state.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    if "messages" not in st.session_state: st.session_state.messages = []
    if "checklist" not in st.session_state: 
        st.session_state.checklist = {k: None for k in ["project_name", "core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations"]}
        st.session_state.checklist["confirmed"] = False
    if "is_complete" not in st.session_state: st.session_state.is_complete = False
    if "final_prompt" not in st.session_state: st.session_state.final_prompt = ""
    if "thai_summary" not in st.session_state: st.session_state.thai_summary = ""
    if "graph" not in st.session_state: st.session_state.graph = build_graph()
    if "scroll_counter" not in st.session_state: st.session_state.scroll_counter = 0

def trigger_scroll():
    st.session_state.scroll_counter += 1

def handle_input(text):
    if not text: return
    st.session_state.messages.append(HumanMessage(content=text))
    with st.spinner(LANG_STRINGS[st.session_state.language]["thinking"]):
        state = {"messages": st.session_state.messages, "checklist": st.session_state.checklist, "is_complete": st.session_state.is_complete, "final_prompt": "", "thai_summary": "", "language": st.session_state.language}
        result = st.session_state.graph.invoke(state)
        st.session_state.messages, st.session_state.checklist = result.get("messages", st.session_state.messages), result.get("checklist", st.session_state.checklist)
        st.session_state.is_complete, st.session_state.final_prompt = result.get("is_complete", False), result.get("final_prompt", "")
        st.session_state.thai_summary = result.get("thai_summary", "")
        if st.session_state.is_complete: st.session_state.show_balloons = True
        trigger_scroll(); st.session_state.focus_chat = True
        save_session(st.session_state.current_session_id, {"messages": serialize_msgs(st.session_state.messages), "checklist": st.session_state.checklist, "is_complete": st.session_state.is_complete, "final_prompt": st.session_state.final_prompt, "thai_summary": st.session_state.thai_summary})
        st.rerun()

# --- Main Logic ---
init_state()
st_hotkeys()

with st.sidebar:
    lang = st.radio(LANG_STRINGS[st.session_state.language]["lang_select"], options=["th", "en"], format_func=lambda x: "🇹🇭 ไทย" if x == "th" else "🇺🇸 EN", index=0 if st.session_state.language == "th" else 1, horizontal=True)
    if lang != st.session_state.language: st.session_state.language = lang; st.rerun()
    st.subheader(LANG_STRINGS[st.session_state.language]["history_title"])
    if st.button(LANG_STRINGS[st.session_state.language]["new_project"], use_container_width=True):
        st.session_state.current_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.session_state.messages, st.session_state.is_complete = [], False
        st.session_state.checklist = {k: None for k in ["project_name", "core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations"]}
        st.session_state.checklist["confirmed"] = False
        st.session_state.focus_chat = True; st.rerun()
    sessions = load_sessions()
    for sid, data in sorted(sessions.items(), reverse=True):
        c1, c2 = st.columns([4, 1])
        name = data.get("checklist", {}).get("project_name") or f"Project {sid}"
        if c1.button(f"📄 {name[:15]}", key=f"load_{sid}", use_container_width=True):
            st.session_state.current_session_id, st.session_state.messages = sid, deserialize_msgs(data.get("messages", []))
            st.session_state.checklist, st.session_state.is_complete = data.get("checklist", {}), data.get("is_complete", False)
            st.session_state.final_prompt, st.session_state.thai_summary = data.get("final_prompt", ""), data.get("thai_summary", "")
            trigger_scroll(); st.session_state.focus_chat = True; st.rerun()
        if c2.button("🗑️", key=f"del_{sid}"): delete_session(sid); st.rerun()

st.title(LANG_STRINGS[st.session_state.language]["title"])
st.caption(LANG_STRINGS[st.session_state.language]["subtitle"])

with st.expander(f"{LANG_STRINGS[st.session_state.language]['progress_title']}", expanded=True):
    edit_mode = st.toggle(LANG_STRINGS[st.session_state.language]["edit_mode"])
    labels = LANG_STRINGS[st.session_state.language]["checklist_labels"]
    r1_c1, r1_c2 = st.columns(2)
    for k, col in zip(["core_objective", "target_user_flow"], [r1_c1, r1_c2]):
        val = st.session_state.checklist.get(k); status = "✅" if is_ok(val) else "❌"
        with col:
            st.markdown(f"**{status} {labels[k]}**")
            if edit_mode:
                new_v = st.text_area(labels[k], value=val if val else "", key=f"ed_{k}", label_visibility="collapsed", height=80)
                if new_v != val: st.session_state.checklist[k] = new_v if new_v.strip() != "" else None; save_session(st.session_state.current_session_id, {"messages": serialize_msgs(st.session_state.messages), "checklist": st.session_state.checklist, "is_complete": st.session_state.is_complete, "final_prompt": st.session_state.final_prompt, "thai_summary": st.session_state.thai_summary})
            elif is_ok(val): st.caption(val)
    r2_c1, r2_c2, r2_c3 = st.columns(3)
    for k, col in zip(["tech_stack", "design_concept", "external_integrations"], [r2_c1, r2_c2, r2_c3]):
        val = st.session_state.checklist.get(k); status = "✅" if is_ok(val) else "❌"
        with col:
            st.markdown(f"**{status} {labels[k]}**")
            if edit_mode:
                new_v = st.text_area(labels[k], value=val if val else "", key=f"ed_{k}", label_visibility="collapsed", height=80)
                if new_v != val: st.session_state.checklist[k] = new_v if new_v.strip() != "" else None; save_session(st.session_state.current_session_id, {"messages": serialize_msgs(st.session_state.messages), "checklist": st.session_state.checklist, "is_complete": st.session_state.is_complete, "final_prompt": st.session_state.final_prompt, "thai_summary": st.session_state.thai_summary})
            elif is_ok(val): st.caption(val)

st.markdown("<br>", unsafe_allow_html=True)

for i, msg in enumerate(st.session_state.messages):
    is_last = (i == len(st.session_state.messages) - 1)
    if isinstance(msg, AIMessage):
        content = msg.content; lines = content.split("\n")
        for line in lines:
            if "[INFO]" in line: st.info(line.replace("[INFO]", "").strip())
            elif "[QUESTION]" in line: st.markdown(f"#### {line.replace('[QUESTION]', '').strip()}")
        bubble_lines = []
        for line in lines:
            if not any(tag in line for tag in ["[INFO]", "[QUESTION]"]):
                if any(tag in line for tag in ["[C1]", "[C2]", "[C3]", "[C4]"]):
                    if not is_last or st.session_state.is_complete:
                        bubble_lines.append(line.replace("[C1]", "• [1]").replace("[C2]", "• [2]").replace("[C3]", "• [3]").replace("[C4]", "• [4]"))
                elif line.strip(): bubble_lines.append(line)
        if bubble_lines:
            st.markdown(f'<div class="ai-container"><div class="chat-bubble ai-bubble">{"<br>".join(bubble_lines)}</div></div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="user-container"><div class="chat-bubble user-bubble">{msg.content}</div></div>', unsafe_allow_html=True)

choices_to_show = []
if st.session_state.messages and isinstance(st.session_state.messages[-1], AIMessage):
    import re
    matches = re.findall(r"\[C?(\d+)\]\s*(.+)", st.session_state.messages[-1].content)
    for num, text in matches: choices_to_show.append((num, text.strip()))

if not st.session_state.is_complete:
    has_choices = len(choices_to_show) > 0
    if has_choices:
        for num, text in choices_to_show:
            if st.button(f"[{num}] {text}", use_container_width=True): handle_input(num)
        if st.button(LANG_STRINGS[st.session_state.language]["advice_button"], type="primary", use_container_width=True): handle_input("ขอคำแนะนำเพิ่มเติมในส่วนนี้")
    
    # --- Dynamic Smart Placeholder ---
    cur_key = "default"
    for k in ["core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations"]:
        if not is_ok(st.session_state.checklist.get(k)):
            cur_key = k; break
    
    base_placeholder = LANG_STRINGS[st.session_state.language]["placeholders"].get(cur_key, LANG_STRINGS[st.session_state.language]["placeholders"]["default"])
    # Append instructions only if buttons actually exist
    if has_choices:
        base_placeholder += LANG_STRINGS[st.session_state.language]["guide_choices"]
        base_placeholder += LANG_STRINGS[st.session_state.language]["guide_advice"]
    
    if prompt := st.chat_input(base_placeholder): handle_input(prompt)

if st.session_state.is_complete:
    if st.session_state.get("show_balloons"): st.balloons(); st.session_state.show_balloons = False
    st.markdown('<div id="scroll-to-completed"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(f"<h2 style='text-align:center; color:#00CC00;'>✨ COMPLETED ✨</h2>", unsafe_allow_html=True)
        st.markdown(f"### {st.session_state.checklist.get('project_name')}"); st.success(st.session_state.thai_summary)
        c1, c2 = st.columns([1, 1])
        with c1:
            st.markdown("### 📄 Master Prompt (English)"); st.code(st.session_state.final_prompt, language="markdown")
            st.download_button(LANG_STRINGS[st.session_state.language]["download"], data=st.session_state.final_prompt, file_name=f"MASTER_PROMPT.md", use_container_width=True)
        with c2:
            st.markdown("### 🏗️ Architecture Visualization")
            def clean(t): return str(t).replace('"', '').replace("'", "").replace("\n", " ").replace("[", "(").replace("]", ")") if t else "N/A"
            mermaid = f'graph TD\nNAME["🚀 {clean(st.session_state.checklist.get("project_name"))}"]\nOBJ["🎯 {clean(st.session_state.checklist.get("core_objective"))}"]\nUSER["👥 {clean(st.session_state.checklist.get("target_user_flow"))}"]\nTECH["💻 {clean(st.session_state.checklist.get("tech_stack"))}"]\nDESIGN["🎨 {clean(st.session_state.checklist.get("design_concept"))}"]\nINTEG["🔌 {clean(st.session_state.checklist.get("external_integrations"))}"]\nNAME --> OBJ\nOBJ --> USER\nUSER --> TECH\nTECH --> DESIGN\nDESIGN --> INTEG\nstyle NAME fill:#f96,style OBJ fill:#f9f,style USER fill:#bbf,style TECH fill:#bfb,style DESIGN fill:#fbf,style INTEG fill:#eee'
            st_mermaid(mermaid); st.info(LANG_STRINGS[st.session_state.language]["next"])

# --- ABSOLUTE FINAL TRIGGER: Smart Scroll & Focus ---
if st.session_state.scroll_counter > 0 or st.session_state.is_complete or st.session_state.get("focus_chat"):
    is_finished = "true" if st.session_state.is_complete else "false"
    should_focus = "true" if st.session_state.get("focus_chat") else "false"
    components.html(f"""
        <!-- Scroll & Focus Counter: {st.session_state.scroll_counter} -->
        <script>
            setTimeout(function() {{
                const isFinished = {is_finished};
                const shouldFocus = {should_focus};
                if (isFinished) {{
                    const anchor = window.parent.document.getElementById('scroll-to-completed');
                    if (anchor) {{ anchor.scrollIntoView({{ behavior: 'smooth', block: 'start' }}); }}
                }} else {{
                    window.parent.scrollTo({{ top: window.parent.document.body.scrollHeight, behavior: 'smooth' }});
                }}
                if (shouldFocus) {{
                    const chatInput = window.parent.document.querySelector('textarea[data-testid="stChatInputTextArea"]');
                    if (chatInput) {{ chatInput.focus(); }}
                }}
            }}, 500);
        </script>
    """, height=0)
    st.session_state.focus_chat = False
