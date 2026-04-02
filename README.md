# The Prompt Architect 🏗️

**The Prompt Architect** is a terminal-based AI tool that helps you design comprehensive "Master Prompts" for AI-driven development. It uses **LangGraph** to orchestrate a structured conversation, ensuring all critical project details are captured before generating the final prompt.

## 🚀 Workflow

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
    
    subgraph "Architect Reasoning"
        UpdateChecklist
        Chat
    end
```

## 📋 The 5-Point Project Checklist
To build a perfect Master Prompt, the Architect collects:
1.  **Core Objective & MVP Features:** What are we building?
2.  **Target User & User Flow:** Who is it for and how do they use it?
3.  **Technical Stack Preferences:** Languages, frameworks, and tools.
4.  **Design Concept & UI/UX Style:** Look and feel (e.g., Minimal, Colorful).
5.  **External Integrations & Constraints:** APIs, auth, or limitations.

## 🛠️ Setup & Usage

1. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Environment Variables:**
   Create a `.env` file with:
   ```env
   OPENROUTER_API_KEY=your_key
   LLM_MODEL=openai/gpt-4o-mini
   ```
3. **Run:**
   ```bash
   python main.py
   ```

## 📄 Output
The final result is saved to `MASTER_PROMPT.md`, which you can copy and paste into tools like **Cursor**, **Windsurf**, or **Claude Dev** to generate your entire application.
