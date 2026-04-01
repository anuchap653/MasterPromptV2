from langgraph.graph import StateGraph, END
from src.state import AgentState
from src.nodes import chat_node, update_checklist_node, generate_prompt_node

def should_continue(state: AgentState):
    """Determine whether to continue chatting or generate the final prompt."""
    if state.get("is_complete"):
        # We can also have an explicit check if the LLM outputted "CHECKLIST_COMPLETE"
        # but relying on the pydantic parser is robust enough.
        return "generate_prompt"
    return "chat"

def build_graph():
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("chat", chat_node)
    workflow.add_node("update_checklist", update_checklist_node)
    workflow.add_node("generate_prompt", generate_prompt_node)
    
    # Set entry point
    workflow.set_entry_point("update_checklist")
    
    # Define edges
    # After updating checklist, go to chat
    workflow.add_edge("update_checklist", "chat")
    
    # After chat, determine what's next based on checklist completeness
    # To prevent endless loop without user input, we'll actually stop after chat.
    # The real flow:
    # 1. User inputs message
    # 2. update_checklist_node extracts data
    # 3. If complete -> generate_prompt
    # 4. If not complete -> chat_node asks question -> END (wait for next user input)
    
    workflow = StateGraph(AgentState)
    workflow.add_node("update_checklist", update_checklist_node)
    workflow.add_node("chat", chat_node)
    workflow.add_node("generate_prompt", generate_prompt_node)
    
    workflow.set_entry_point("update_checklist")
    
    workflow.add_conditional_edges(
        "update_checklist",
        should_continue,
        {
            "chat": "chat",
            "generate_prompt": "generate_prompt"
        }
    )
    
    workflow.add_edge("chat", END)
    workflow.add_edge("generate_prompt", END)
    
    return workflow.compile()
