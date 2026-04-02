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
        return "1. Core Objective: None\n2. User Flow: None\n3. Tech Stack: None\n4. Design Concept: None\n5. Integrations: None"
    status = []
    for k, v in checklist_dict.items():
        val_str = v if v else "None"
        status.append(f"- {k}: {val_str}")
    return "\n".join(status)

def chat_node(state: AgentState) -> dict:
    llm = _get_llm()
    checklist = state.get("checklist", {})
    
    sys_msg_content = SYSTEM_PROMPT.format(checklist_status=format_checklist_status(checklist))
    messages = [SystemMessage(content=sys_msg_content)] + list(state["messages"])
    
    response = llm.invoke(messages)
    return {"messages": [response]}

def update_checklist_node(state: AgentState) -> dict:
    llm = _get_json_llm()
    current_checklist = state.get("checklist", {})
    
    # We ask the LLM to extract or update the checklist based on the conversation so far.
    parser = PydanticOutputParser(pydantic_object=ProjectChecklist)
    
    prompt = f"""Based on the following conversation, extract the current known project requirements into the 5 checklist categories.
IMPORTANT: If the user typed a NUMBER (e.g., "1", "2"), look at the AI's previous message to see what that choice represents and extract that full description.
If a category is not yet discussed, preserve the value from the 'Previous checklist state' if it exists, otherwise set to null.

Previous checklist state: {json.dumps(current_checklist)}

Conversation History:
"""
    # Use more context (last 10 messages) to ensure choices are visible
    for msg in state["messages"][-10:]: 
        role = "User" if isinstance(msg, HumanMessage) else "AI"
        prompt += f"{role}: {msg.content}\n"
        
    prompt += f"\n\n{parser.get_format_instructions()}"
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        parsed = parser.invoke(response.content)
        new_checklist = parsed.model_dump()
        
        # Determine if complete (all fields must be non-null and not just whitespace or 'none')
        is_complete = all(
            v is not None and 
            isinstance(v, str) and 
            len(v.strip()) >= 1 and 
            v.lower().strip() != "none" and 
            v.lower().strip() != "null"
            for v in new_checklist.values()
        )
        
        return {
            "checklist": new_checklist,
            "is_complete": is_complete
        }
    except Exception as e:
        # If parsing fails, don't crash, just log and continue with current state
        print(Fore.RED + f"Note: Optimization in progress... (Parsing issue: {e})")
        return {"checklist": current_checklist, "is_complete": False}

def generate_prompt_node(state: AgentState) -> dict:
    checklist = state.get("checklist", {})
    
    # Simple formatting of the master prompt
    final_prompt = MASTER_PROMPT_TEMPLATE.format(
        project_name="New Application", # Could also be extracted
        core_objective=checklist.get("core_objective", "N/A"),
        target_user_flow=checklist.get("target_user_flow", "N/A"),
        tech_stack=checklist.get("tech_stack", "N/A"),
        design_concept=checklist.get("design_concept", "N/A"),
        external_integrations=checklist.get("external_integrations", "N/A")
    )
    
    return {"final_prompt": final_prompt}
