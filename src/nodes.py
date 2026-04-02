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
    
    if "gemini" in model_name.lower():
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            temperature=0.7,
            max_tokens=2048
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
    
    sys_msg_content = SYSTEM_PROMPT.format(
        checklist_status=format_checklist_status(checklist),
        language="THAI" if language == "th" else "ENGLISH"
    )
    # Append a strict reminder at the end of system message
    sys_msg_content += "\n\nCRITICAL: You MUST include [INFO], [QUESTION], and EXACTLY 4 CHOICES labeled [C1], [C2], [C3], [C4] in your response. DO NOT ask open questions."
    
    messages = [SystemMessage(content=sys_msg_content)] + list(state["messages"])
    
    response = llm.invoke(messages)
    return {"messages": [response]}

def update_checklist_node(state: AgentState) -> dict:
    llm = _get_json_llm()
    current_checklist = state.get("checklist", {})
    parser = PydanticOutputParser(pydantic_object=ProjectChecklist)
    
    prompt = f"""Extract project requirements from the conversation.
    
    STRICT RULES:
    1. ALWAYS generate a creative 'project_name' in English if you know the core objective.
    2. Extract only EXPLICITLY confirmed or selected values.
    3. If user picks a number (e.g., "1"), map it to the description from your PREVIOUS message.
    4. Set 'confirmed' to true ONLY if the user explicitly confirms the final review summary.
    5. Keep all extracted values in 100% English.
    
    Current Checklist State: {json.dumps(current_checklist)}
    
    Conversation:
    """
    for msg in state["messages"]: 
        role = "User" if isinstance(msg, HumanMessage) else "AI"
        prompt += f"{role}: {msg.content}\n"
        
    prompt += f"\n\n{parser.get_format_instructions()}"
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        
        # Robust JSON Extraction using Regex
        import re
        json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
        if not json_match:
            return {"checklist": current_checklist, "is_complete": False}
            
        parsed = json.loads(json_match.group(0))
        new_checklist = parsed
        
        def is_valid(v):
            if v is None: return False
            if isinstance(v, bool): return True
            val = str(v).lower().strip()
            return val not in ["", "null", "none", "n/a", "pending"] and len(val) >= 2

        # PRESERVATION & MERGE
        final_checklist = current_checklist.copy()
        for k, v in new_checklist.items():
            if is_valid(v):
                final_checklist[k] = v

        # FALLBACK: Auto-name if objective exists
        if not is_valid(final_checklist.get("project_name")) and is_valid(final_checklist.get("core_objective")):
            final_checklist["project_name"] = " ".join(str(final_checklist["core_objective"]).split()[:2]) + " App"

        # Check essential fields
        core_fields = ["core_objective", "target_user_flow", "tech_stack", "design_concept", "external_integrations"]
        all_core_filled = all(is_valid(final_checklist.get(f)) for f in core_fields)
        
        # Determine is_complete
        is_complete = all_core_filled and final_checklist.get("confirmed") == True
        
        return {"checklist": final_checklist, "is_complete": is_complete}
    except Exception as e:
        print(f"Extraction Error: {e}")
        return {"checklist": current_checklist, "is_complete": False}

def generate_prompt_node(state: AgentState) -> dict:
    checklist = state.get("checklist", {})
    llm = _get_llm()
    
    # One final call to generate everything in one shot
    system_instruction = """You are a Master Prompt Architect. 
Your task is to generate the FINAL result in JSON format:
{
  "master_prompt": "A 100% English, highly professional technical prompt based on the checklist.",
  "thai_summary": "A brief summary of what this project is and its features in THAI for the user."
}
"""
    user_data = f"""Project Name: {checklist.get('project_name', 'New Application')}
Checklist: {json.dumps(checklist)}
Template: {MASTER_PROMPT_TEMPLATE}
"""
    
    response = llm.invoke([
        SystemMessage(content=system_instruction),
        HumanMessage(content=user_data)
    ])
    
    # Parse JSON (handle markdown code blocks and extra text if present)
    import re
    json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
    if json_match:
        content = json_match.group(0)
    else:
        content = response.content

    try:
        parsed = json.loads(content)
        return {
            "final_prompt": parsed.get("master_prompt", ""),
            "thai_summary": parsed.get("thai_summary", "สถาปนิกออกแบบเสร็จเรียบร้อยแล้ว!")
        }
    except:
        return {
            "final_prompt": response.content,
            "thai_summary": "สถาปนิกออกแบบเสร็จเรียบร้อยแล้ว!"
        }
