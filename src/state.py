from typing import TypedDict, Annotated, Sequence, Optional
from langchain_core.messages import BaseMessage
import operator
from pydantic import BaseModel, Field

class ProjectChecklist(BaseModel):
    """The 6 essential data points required to generate a Master Prompt."""
    project_name: Optional[str] = Field(default=None, description="A creative English name for the project")
    core_objective: Optional[str] = Field(default=None, description="Core Objective & MVP Features")
    target_user_flow: Optional[str] = Field(default=None, description="Target User & User Flow")
    tech_stack: Optional[str] = Field(default=None, description="Technical Stack Preferences")
    design_concept: Optional[str] = Field(default=None, description="Design Concept & UI/UX Style")
    external_integrations: Optional[str] = Field(default=None, description="External Integrations & Constraints")
    confirmed: Optional[bool] = Field(default=False, description="Whether the user has confirmed the final review")

class AgentState(TypedDict):
    """State dictionary for LangGraph."""
    messages: Annotated[Sequence[BaseMessage], operator.add]
    checklist: dict
    is_complete: bool
    final_prompt: str
    thai_summary: str
    language: str # 'th' or 'en'
