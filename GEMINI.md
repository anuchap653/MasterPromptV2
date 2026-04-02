# GEMINI.md - The Prompt Architect (Streamlit Version)

This file provides instructional context for Gemini CLI when interacting with this repository.

## Project Overview
**The Prompt Architect** is a Streamlit-based web application designed to help developers create high-quality "Master Prompts" through an interactive architectural dialogue. It leverages **LangGraph** to manage the conversation state and ensure all project requirements are met before generation.

### Core Technologies
- **UI:** Streamlit (Custom Minimalist Chat UI)
- **Orchestration:** LangGraph
- **LLM Framework:** LangChain
- **Persistence:** JSON-based session storage (`chat_sessions.json`)
- **Visuals:** Mermaid.js for architecture diagrams

---

## Architecture & Flow
The application follows a state-based workflow defined in `src/graph.py`:

1. **`chat_node`**: AI persona as a consultant, providing structured choices [C1-C4] and advice [INFO].
2. **`update_checklist_node`**: Extracts requirements (Objective, Flow, Tech Stack, Design, Integrations) and auto-generates a Project Name.
3. **`generate_prompt_node`**: Once confirmed, generates the final English Master Prompt and a Thai summary.

---

## Development Conventions
- **Language:** Internal state and Master Prompts are 100% English. UI and Chat are bilingual (TH/EN).
- **UI Spacing:** Maintain minimalist aesthetics with specific focus on auto-scrolling and auto-focusing behavior.
- **State Management:** Use `AgentState` in `src/state.py` and Streamlit's `session_state`.
