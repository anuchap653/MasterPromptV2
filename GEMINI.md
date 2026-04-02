# GEMINI.md - The Prompt Architect

This file provides instructional context for Gemini CLI when interacting with this repository.

## Project Overview
**The Prompt Architect** is a terminal-based AI assistant designed to help developers create high-quality "Master Prompts" for AI-driven development tools (like Cursor, Windsurf, or Claude Dev). It uses **LangGraph** to manage an iterative conversation that ensures five key project dimensions are defined before generating a final architectural prompt.

### Core Technologies
- **Language:** Python 3.9+
- **Orchestration:** LangGraph (State machine for agentic workflows)
- **LLM Framework:** LangChain
- **Supported Models:** 
  - Google Gemini (`gemini-1.5-flash`, `gemini-2.0-flash`) via `ChatGoogleGenerativeAI`
  - OpenRouter models via `ChatOpenAI`
- **Validation:** Pydantic (for structured data extraction)
- **UI:** Colorama (terminal coloring)

---

## Architecture & Flow
The application follows a state-based workflow defined in `src/graph.py`:

```mermaid
graph TD
    Start((Start)) --> UserInput[User Input]
    UserInput --> UpdateChecklist[Node: Update Checklist]
    UpdateChecklist --> CheckCompletion{Is Checklist Complete?}
    
    CheckCompletion -- No --> Chat[Node: Chat & Ask Questions]
    Chat --> UserInput
    
    CheckCompletion -- Yes --> GeneratePrompt[Node: Generate Master Prompt]
    GeneratePrompt --> SaveFile[Save MASTER_PROMPT.md]
    SaveFile --> End((End))
```

1.  **`update_checklist` (Node):** Extracts project details from the conversation and updates a 5-point checklist:
    - Core Objective & MVP Features
    - Target User & User Flow
    - Technical Stack Preferences
    - Design Concept & UI/UX Style
    - External Integrations & Constraints
2.  **`chat` (Node):** If the checklist is incomplete, the AI asks targeted questions based on missing information.
3.  **`generate_prompt` (Node):** Once all items are filled, it compiles the "Master Prompt" using a template and saves it to `MASTER_PROMPT.md`.

### File Map
- `main.py`: Entry point and interactive chat loop.
- `src/state.py`: Defines `AgentState` and `ProjectChecklist` schemas.
- `src/nodes.py`: Logic for LLM calls, checklist extraction, and prompt generation.
- `src/graph.py`: LangGraph workflow definition.
- `src/prompts.py`: System instructions and templates.

---

## Building and Running

### Prerequisites
- Python 3.9 or higher.
- A virtual environment is recommended (`venv/` directory is already present).

### Setup
1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
2.  **Environment Variables:**
    Create a `.env` file with the following:
    ```env
    LLM_MODEL=gemini-2.0-flash  # or your preferred model
    GOOGLE_API_KEY=your_google_api_key
    # OR if using OpenRouter:
    # OPENROUTER_API_KEY=your_openrouter_api_key
    ```

### Execution
Run the main application:
```bash
python main.py
```

---

## Development Conventions

- **State Management:** Always use `AgentState` in `src/state.py` to pass data between nodes.
- **LLM Initialization:** Use the `_get_llm()` helper in `src/nodes.py` to ensure consistent model selection and API key handling.
- **Prompting:** Update `src/prompts.py` for any changes to the AI's persona or the final output format.
- **Language Support:** The system is designed to respond in Thai if the user initiates conversation in Thai.
- **Surgical Edits:** When modifying nodes, ensure the `TypedDict` return values match the keys expected by `AgentState`.
