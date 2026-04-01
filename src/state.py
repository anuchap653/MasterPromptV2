from typing import TypedDict, Annotated, Sequence, Optional
from langchain_core.messages import BaseMessage
import operator
from pydantic import BaseModel, Field

class ProjectChecklist(BaseModel):
    """The 5 essential data points required to generate a Master Prompt."""
    core_objective: Optional[str] = Field(default=None, description="Core Objective & MVP Features")
    target_user_flow: Optional[str] = Field(default=None, description="Target User & User Flow")
    tech_stack: Optional[str] = Field(default=None, description="Technical Stack Preferences")
    design_concept: Optional[str] = Field(default=None, description="Design Concept & UI/UX Style")
    external_integrations: Optional[str] = Field(default=None, description="External Integrations & Constraints")

class AgentState(TypedDict):
    """State dictionary for LangGraph."""
    messages: Annotated[Sequence[BaseMessage], operator.add]
    checklist: dict
    is_complete: bool
    final_prompt: str
