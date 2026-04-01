import os
import sys
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from src.graph import build_graph
from colorama import init, Fore, Style

# Initialize colorama for colored terminal output
init(autoreset=True)

def main():
    print(Fore.CYAN + Style.BRIGHT + "=========================================")
    print(Fore.CYAN + Style.BRIGHT + "   Welcome to The Prompt Architect   ")
    print(Fore.CYAN + Style.BRIGHT + "=========================================")
    
    # Load env vars
    load_dotenv()
    
    model_name = os.getenv("LLM_MODEL", "gemini-1.5-flash")
    if "gemini" in model_name.lower():
        if not os.getenv("GOOGLE_API_KEY") or "AIza" not in os.getenv("GOOGLE_API_KEY"):
            print(Fore.RED + "Error: GOOGLE_API_KEY not found or invalid in .env file.")
            print(Fore.YELLOW + "Please update your .env file and restart.")
            sys.exit(1)
    else:
        if not os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENROUTER_API_KEY") == "your_openrouter_api_key_here":
            print(Fore.RED + "Error: OPENROUTER_API_KEY not found in .env file.")
            print(Fore.YELLOW + "Please update your .env file and restart.")
            sys.exit(1)

    app = build_graph()
    
    # Initialize State
    state = {
        "messages": [],
        "checklist": {},
        "is_complete": False,
        "final_prompt": ""
    }

    print(Fore.GREEN + "\nArchitect: Hello! I'm your Prompt Architect. Let's design your next application.")
    print(Fore.GREEN + "Tell me a bit about what you want to build.")
    
    while True:
        try:
            user_input = input(Fore.YELLOW + "\nYou: " + Style.RESET_ALL)
            if user_input.lower() in ["quit", "exit", "q"]:
                break
                
            state["messages"].append(HumanMessage(content=user_input))
            
            # Show thinking status
            print(Fore.CYAN + "\nArchitect is thinking...", end="\r")
            
            # Run graph
            result = app.invoke(state)
            
            # Clear thinking status line
            print(" " * 30, end="\r")
            
            # Update local state with result
            state["messages"] = result.get("messages", state["messages"])
            state["checklist"] = result.get("checklist", state["checklist"])
            state["is_complete"] = result.get("is_complete", state["is_complete"])
            state["final_prompt"] = result.get("final_prompt", state["final_prompt"])
            
            # Print AI response
            if state.get("is_complete") and state.get("final_prompt"):
                # ... (existing completion logic)
                print(Fore.CYAN + "\n" + "="*50)
                print(Fore.CYAN + "🎉 Checklist Complete! Generating Master Prompt...")
                print(Fore.CYAN + "="*50 + "\n")
                
                print(Fore.WHITE + state["final_prompt"])
                
                # Save to file
                with open("MASTER_PROMPT.md", "w") as f:
                    f.write(state["final_prompt"])
                print(Fore.GREEN + "\n✅ Master Prompt saved to MASTER_PROMPT.md!")
                break
            else:
                # Print the latest AI message with color parsing
                latest_msg = state["messages"][-1].content
                
                print("\n" + Fore.GREEN + "Architect:")
                
                # Split and colorize
                for line in latest_msg.split("\n"):
                    if "[INFO]" in line:
                        print(Fore.WHITE + line.replace("[INFO]", "").strip())
                    elif "[QUESTION]" in line:
                        print(Fore.YELLOW + Style.BRIGHT + line.replace("[QUESTION]", "").strip())
                    elif "[CHOICES]" in line:
                        print(Fore.CYAN + line.replace("[CHOICES]", "").strip())
                    else:
                        print(Fore.GREEN + line)

                # Show visual checklist progress
                checklist = state.get("checklist", {})
                print(Fore.BLACK + Style.BRIGHT + "\n--- Progress Checklist ---")
                keys = [
                    ("core_objective", "Objective"),
                    ("target_user_flow", "User Flow"),
                    ("tech_stack", "Tech Stack"),
                    ("design_concept", "Design"),
                    ("external_integrations", "Integrations")
                ]
                for key, label in keys:
                    val = checklist.get(key)
                    status = Fore.GREEN + "✅" if (val and len(str(val)) > 1) else Fore.RED + "❌"
                    print(f"{status} {Fore.WHITE}{label}", end="  ")
                print("\n" + Fore.BLACK + Style.BRIGHT + "--------------------------")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(Fore.RED + f"\nAn error occurred: {e}")
            break

if __name__ == "__main__":
    main()
