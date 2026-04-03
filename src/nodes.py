import os
import json
from colorama import Fore, Style
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.output_parsers import PydanticOutputParser
from src.state import AgentState, ProjectChecklist
from src.prompts import SYSTEM_PROMPT, MASTER_PROMPT_TEMPLATE

def _get_llm():
    model_name = os.getenv("LLM_MODEL", "gemini-1.5-flash")
    hf_token = os.getenv("HUGGINGFACEHUB_API_TOKEN")
    
    if "gemini" in model_name.lower():
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.7,
            max_tokens=2048
        )
    
    # If Hugging Face token is provided and model looks like an HF model
    if hf_token and ("/" in model_name or "llama" in model_name.lower()):
        return ChatOpenAI(
            model=model_name,
            openai_api_base="https://router.huggingface.co/v1/",
            openai_api_key=hf_token,
            max_tokens=2048,
            temperature=0.7
        )
    
    return ChatOpenAI(
        model=model_name,
        openai_api_base="https://openrouter.ai/api/v1",
        openai_api_key=os.getenv("OPENROUTER_API_KEY"),
        max_tokens=2048
    )

def _get_json_llm():
    # OpenRouter supports JSON response format with some models,
    # but for broad compatibility we can use prompt instructions + standard parsing.
    return _get_llm()

def format_checklist_status(checklist_dict):
    if not checklist_dict:
        return "1. Project Name: None\n2. Core Objective: None\n3. User Flow: None\n4. Tech Stack: None\n5. Design Concept: None\n6. Integrations: None"
    
    labels = {
        "project_name": "1. Project Name",
        "core_objective": "2. Core Objective",
        "target_user_flow": "3. User Flow",
        "tech_stack": "4. Tech Stack",
        "design_concept": "5. Design Concept",
        "external_integrations": "6. Integrations"
    }
    
    status = []
    for key, label in labels.items():
        val = checklist_dict.get(key)
        val_str = val if val else "None"
        status.append(f"{label}: {val_str}")
    return "\n".join(status)

def chat_node(state: AgentState) -> dict:
    llm = _get_llm()
    checklist = state.get("checklist", {})
    language = state.get("language", "th")
    
    # Define strictly ordered fields
    core_fields = ["core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations"]
    
    # The current topic is the first one that is None or Empty
    current_topic = next((f for f in core_fields if not checklist.get(f)), "final_review")
    
    status_str = format_checklist_status(checklist)
    sys_msg_content = SYSTEM_PROMPT.format(
        checklist_status=status_str,
        language="THAI" if language == "th" else "ENGLISH"
    )
    
    # STRICTURE: Force focus on current_topic only
    focus_directive = f"\n\n[STRICT DIRECTIVE] Focus ONLY on resolving the topic: '{current_topic}'. Even if the user asks something else, answer them and then ASK the '{current_topic}' question again with choices [C1-C4]. DO NOT move to the next topic until '{current_topic}' is filled."
    sys_msg_content += focus_directive
    
    messages = [SystemMessage(content=sys_msg_content)] + list(state["messages"])
    
    response = llm.invoke(messages)
    return {"messages": [response]}

def update_checklist_node(state: AgentState) -> dict:
    llm = _get_json_llm()
    current_checklist = state.get("checklist", {})
    parser = PydanticOutputParser(pydantic_object=ProjectChecklist)
    
    last_user_msg = ""
    for msg in reversed(state["messages"]):
        if isinstance(msg, HumanMessage):
            last_user_msg = msg.content
            break

    # --- FAST PATH FOR CONFIRMATION ---
    core_fields = ["core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations"]
    all_core_filled = all(current_checklist.get(f) is not None for f in core_fields)
    
    if all_core_filled:
        if any(word in last_user_msg.lower() for word in ["confirm", "✅", "ยืนยัน", "ตกลง", "ถูกต้อง", "เริ่มสร้าง"]):
            if not any(word in last_user_msg.lower() for word in ["edit", "แก้ไข", "เปลี่ยน"]):
                current_checklist["confirmed"] = True
                return {"checklist": current_checklist, "is_complete": True}

    prompt = f"""Extract project requirements into JSON.
    
    STRICT RULES:
    1. Translate requirements to Technical English.
    2. Map numbers to descriptions from AI's PREVIOUS message.
    3. EDITING: If user selects an "Edit" choice, set that field to null.
    4. CONFIRMATION: If user confirms (e.g. "Confirm", "Yes", "✅"), set 'confirmed' to true.
    5. Keep existing values if the user didn't change them.
    
    Current Status: {json.dumps(current_checklist)}
    User said: "{last_user_msg}"
    
    Recent Chat:
    """
    for msg in state["messages"][-6:]: 
        role = "User" if isinstance(msg, HumanMessage) else "AI"
        prompt += f"{role}: {msg.content}\n"
        
    prompt += f"\n\n{parser.get_format_instructions()}"
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        import re
        json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
        if not json_match:
            return {"checklist": current_checklist, "is_complete": False}
            
        new_checklist = json.loads(json_match.group(0))
        
        final_checklist = current_checklist.copy()
        for k, v in new_checklist.items():
            if v is None or str(v).lower() in ["null", "none", "unknown"]:
                final_checklist[k] = None
            else:
                val_str = str(v).lower().strip()
                if len(val_str) >= 2 and val_str not in ["n/a", "pending"]:
                    final_checklist[k] = v

        # Manual override for confirmation keywords
        if any(word in last_user_msg.lower() for word in ["confirm", "✅", "ยืนยัน", "ตกลง", "ถูกต้อง"]):
            final_checklist["confirmed"] = True
        if any(word in last_user_msg.lower() for word in ["edit", "แก้ไข", "เปลี่ยน"]):
            final_checklist["confirmed"] = False

        all_core_filled_now = all(final_checklist.get(f) is not None for f in core_fields)
        is_complete = all_core_filled_now and final_checklist.get("confirmed") == True
        
        return {"checklist": final_checklist, "is_complete": is_complete}
    except Exception as e:
        print(f"Extraction Error: {e}")
        return {"checklist": current_checklist, "is_complete": False}

def generate_prompt_node(state: AgentState) -> dict:
    checklist = state.get("checklist", {})
    llm = _get_llm()
    
    system_instruction = f"""You are a Master Prompt Architect. 
Your task is to generate a professional, high-quality technical blueprint in JSON format.

STRUCTURE FOR 'master_prompt':
Use Markdown headers (##) for these sections:
1. Executive Summary
2. Technical Architecture (Stack: {checklist.get('tech_stack')})
3. System Logic Flow (MANDATORY: Include a detailed Mermaid.js graph TD flowchart.)
4. User Experience & Flow
5. UI/UX Design Specifications
6. Integration Requirements

OUTPUT FORMAT:
{{
  "master_prompt": "The full structured Markdown text...",
  "thai_summary": "สรุปสั้นๆ เป็นภาษาไทย..."
}}
"""
    user_data = f"Checklist Data: {json.dumps(checklist)}"
    
    try:
        response = llm.invoke([
            SystemMessage(content=system_instruction),
            HumanMessage(content=user_data)
        ])
        
        import re
        json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
        content = json_match.group(0) if json_match else response.content
        parsed = json.loads(content)
        
        final_msg = AIMessage(content=f"✅ {parsed.get('thai_summary', 'สถาปนิกออกแบบแผนผังระบบเสร็จสมบูรณ์แล้ว!')}\n\nพิมพ์เขียวของคุณพร้อมใช้งานแล้ว คุณสามารถดาวน์โหลดหรือก๊อปปี้ได้ที่แผงควบคุมด้านขวา")
        
        return {
            "final_prompt": parsed.get("master_prompt", response.content),
            "thai_summary": parsed.get("thai_summary", "สถาปนิกออกแบบแผนผังระบบเสร็จสมบูรณ์แล้ว!"),
            "is_complete": True,
            "checklist": checklist,
            "messages": [final_msg]
        }
    except Exception as e:
        print(f"Generation Error: {e}")
        return {
            "final_prompt": response.content,
            "thai_summary": "สถาปนิกออกแบบแผนผังระบบเสร็จสมบูรณ์แล้ว!",
            "is_complete": True,
            "checklist": checklist,
            "messages": [AIMessage(content="✅ ออกแบบพิมพ์เขียวเสร็จเรียบร้อยแล้วครับ!")]
        }
