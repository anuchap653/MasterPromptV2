import streamlit as st
import streamlit.components.v1 as components

LANG_STRINGS = {
    "th": {
        "title": "The Prompt Architect", "subtitle": "สถาปนิกออกแบบ Master Prompt",
        "progress_title": "🏗️ ความคืบหน้า", "history_title": "🕒 ประวัติ", "new_project": "+ ใหม่",
        "login_tab": "🔑 เข้าสู่ระบบ", "signup_tab": "📝 สมัครสมาชิก", "logout": "🚪 ออกจากระบบ",
        "checklist_labels": {"project_name": "🚀 ชื่อโปรเจกต์", "core_objective": "🎯 วัตถุประสงค์หลัก", "target_user_flow": "👥 กลุ่มเป้าหมาย", "tech_stack": "💻 เทคโนโลยีที่ใช้", "design_concept": "🎨 การออกแบบ & UI", "external_integrations": "🔌 การเชื่อมต่อภายนอก"},
        "advice_button": "[A] 💡 ขอคำแนะนำ (Advice)", "guide_choices": " หรือกด [1-4]", "guide_advice": " หรือกด [A]",
        "placeholders": {
            "core_objective": "🎯 ระบุวัตถุประสงค์...", "target_user_flow": "👥 อธิบายกลุ่มผู้ใช้...",
            "tech_stack": "💻 เลือกเทคโนโลยี...", "design_concept": "🎨 ระบุสไตล์ UI...",
            "external_integrations": "🔌 ระบุการเชื่อมต่อ...", "default": "⌨️ พิมพ์คำถามหรือคำอธิบายของคุณ..."
        }
    },
    "en": {
        "title": "The Prompt Architect", "subtitle": "Master Prompt Designer",
        "progress_title": "🏗️ Progress", "history_title": "🕒 History", "new_project": "+ New",
        "login_tab": "🔑 Login", "signup_tab": "📝 Sign Up", "logout": "🚪 Logout",
        "checklist_labels": {"project_name": "🚀 Project Name", "core_objective": "🎯 Core Objective", "target_user_flow": "👥 User Flow", "tech_stack": "💻 Tech Stack", "design_concept": "🎨 Design Concept", "external_integrations": "🔌 Integrations"},
        "advice_button": "[A] 💡 Ask Advice", "guide_choices": " or press [1-4]", "guide_advice": " or press [A]",
        "placeholders": {
            "core_objective": "🎯 Describe objective...", "target_user_flow": "👥 Describe users...",
            "tech_stack": "💻 Choose tech...", "design_concept": "🎨 Describe UI style...",
            "external_integrations": "🔌 Any APIs?...", "default": "⌨️ Type your question or description..."
        }
    }
}

def is_ok(v):
    if v is None: return False
    if isinstance(v, bool): return v
    s = str(v).lower().strip()
    return s not in ["", "none", "null", "n/a", "pending", "false"] and len(s) >= 2

def inject_custom_css():
    st.markdown("""
        <style>
        .stMainBlockContainer { padding-top: 2rem !important; }
        
        /* Auth Header Branding */
        .auth-header { text-align: center; margin-bottom: 20px; padding-top: 10px; }
        .auth-header h1 { font-size: 2rem; color: #1E293B; margin-bottom: 0px; }
        .auth-header p { color: #64748B; font-size: 0.9rem; }
        
        /* Center the container content */
        [data-testid="stVerticalBlockBorderWrapper"] {
            max-width: 450px;
            margin: 0 auto;
        }

        /* General Button Styling (Left-aligned for Choices) */
        div.stButton > button {
            text-align: left !important;
            justify-content: flex-start !important;
            padding-left: 20px !important;
            width: 100% !important;
            display: flex !important;
            min-height: 45px !important;
        }
        div.stButton > button [data-testid="stMarkdownContainer"] {
            text-align: left !important;
            width: 100% !important;
        }
        div.stButton > button [data-testid="stMarkdownContainer"] p {
            text-align: left !important;
        }

        /* Specific for Main Submit Buttons in Auth Forms (Keep Centered) */
        div[data-testid="stFormSubmitButton"] button { 
            background-color: #007AFF !important; 
            color: white !important; 
            width: 100% !important;
            justify-content: center !important;
            border-radius: 8px !important;
            height: 45px !important;
            font-weight: 600 !important;
        }
        
        /* Chat Design */
        .chat-bubble { padding: 12px 18px; margin-bottom: 8px; display: inline-block; max-width: 80%; line-height: 1.6; font-size: 0.95rem; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
        .user-bubble { background-color: #007AFF; color: #FFFFFF !important; border-radius: 18px 18px 4px 18px; text-align: left; }
        .ai-bubble { background-color: #E9E9EB; color: #1C1C1E; border-radius: 18px 18px 18px 4px; text-align: left; border: 1px solid #D1D1D6; }
        .user-container { display: flex; justify-content: flex-end; margin-bottom: 15px; padding-right: 5px; }
        .ai-container { display: flex; justify-content: flex-start; margin-bottom: 15px; padding-left: 5px; }
        [data-testid="stMarkdownContainer"] p { margin-bottom: 0 !important; }
        .stAlert { margin-bottom: 15px !important; }
        </style>
    """, unsafe_allow_html=True)

def st_mermaid(code: str):
    components.html(f"""<div class="mermaid" style="background-color: white; padding: 20px; border-radius: 12px; border: 1px solid #e5e7eb; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);">{code}</div><script type="module">import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';mermaid.initialize({{startOnLoad: true, theme: 'neutral', flowchart: {{ curve: 'basis', padding: 30, nodeSpacing: 50, rankSpacing: 50, htmlLabels: true }}, themeVariables: {{ 'fontFamily': 'ui-sans-serif, system-ui, sans-serif', 'fontSize': '14px', 'primaryColor': '#ffffff', 'nodeBorder': '#d1d5db', 'mainBkg': '#ffffff', 'lineColor': '#94a3b8', 'textColor': '#1e293b' }}}});</script>""", height=500, scrolling=True)

def st_hotkeys():
    components.html("""<script>const doc = window.parent.document;doc.addEventListener('keydown', function(e) {if (['input', 'textarea'].includes(doc.activeElement.tagName.toLowerCase())) return;const key = e.key.toLowerCase();if (['1', '2', '3', '4', 'a'].includes(key)) {const buttons = doc.querySelectorAll('button');for (let btn of buttons) {const tag = '[' + key.toUpperCase() + ']';if (btn.innerText.toUpperCase().startsWith(tag)) { btn.click(); break; }}}});</script>""", height=0)

def st_scroll_focus(counter, complete):
    is_fin = "true" if complete else "false"
    components.html(f"""
        <!-- Scroll & Focus Counter: {counter} -->
        <script>
            setTimeout(function() {{
                const isFinished = {is_fin};
                if (isFinished) {{
                    const anchor = window.parent.document.getElementById('scroll-to-completed');
                    if (anchor) anchor.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
                }} else {{
                    window.parent.scrollTo({{ top: window.parent.document.body.scrollHeight, behavior: 'smooth' }});
                }}
                const chatInput = window.parent.document.querySelector('textarea[data-testid="stChatInputTextArea"]');
                if (chatInput) chatInput.focus();
            }}, 500);
        </script>
    """, height=0)
