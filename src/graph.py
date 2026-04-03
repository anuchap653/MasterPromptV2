from langgraph.graph import StateGraph, END
from src.state import AgentState
from src.nodes import chat_node, update_checklist_node, generate_prompt_node

def should_continue(state: AgentState):
    """Determine whether to continue chatting or generate the final prompt."""
    if state.get("is_complete"):
        return "generate_prompt"
    return "chat"

def build_graph():
    workflow = StateGraph(AgentState)
    
    # 1. Add all nodes
    workflow.add_node("update_checklist", update_checklist_node)
    workflow.add_node("chat", chat_node)
    workflow.add_node("generate_prompt", generate_prompt_node)
    
    # 2. Define the flow
    workflow.set_entry_point("update_checklist")
    
    # After extraction, decide whether to ask more or finish
    workflow.add_conditional_edges(
        "update_checklist",
        should_continue,
        {
            "chat": "chat",
            "generate_prompt": "generate_prompt"
        }
    )
    
    # Chat node stops and waits for user input
    workflow.add_edge("chat", END)
    
    # Generation node finishes the project
    workflow.add_edge("generate_prompt", END)
    
    return workflow.compile()
