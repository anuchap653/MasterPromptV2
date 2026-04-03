"use client";

import { useState, useEffect, useRef, useMemo } from "react";
import { createClient } from "@/lib/supabase";
import { MessageSquare, LogOut, Send, CheckCircle2, Circle, Settings, Layout, Download, ChevronRight, User, Sparkles, Terminal, Plus, History, Trash2, Copy, Edit2, Check, Activity, Boxes, Cpu, Layers, PanelLeftClose, PanelLeft, PanelRightClose, PanelRight, Sun, Moon, Target as TargetIcon } from "lucide-react";
import mermaid from "mermaid";

const BACKEND_URL = "/api";

export default function Home() {
  const [user, setUser] = useState<any>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authMode, setAuthMode] = useState<"login" | "signup">("login");
  
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [showLeftSidebar, setShowLeftSidebar] = useState(true);
  const [showRightSidebar, setShowRightSidebar] = useState(true);

  const [currentSessionId, setCurrentSessionId] = useState("");
  const [sessions, setSessions] = useState<any>({});
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [checklist, setChecklist] = useState<any>({
    project_name: null, core_objective: null, target_user_flow: null,
    tech_stack: null, design_concept: null, external_integrations: null, confirmed: false
  });
  const [isComplete, setIsComplete] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [finalPrompt, setFinalPrompt] = useState("");
  const [thaiSummary, setThaiSummary] = useState("");
  const [copiedId, setCopiedId] = useState<number | null>(null);

  const supabase = createClient();
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const mermaidRef = useRef<HTMLDivElement>(null);

  // --- Theme Logic ---
  useEffect(() => {
    const savedTheme = localStorage.getItem("theme");
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    if (savedTheme === "dark" || (!savedTheme && prefersDark)) {
      setIsDarkMode(true);
      document.documentElement.classList.add("dark");
    }
  }, []);

  const toggleTheme = () => {
    const newMode = !isDarkMode;
    setIsDarkMode(newMode);
    if (newMode) {
      document.documentElement.classList.add("dark");
      localStorage.setItem("theme", "dark");
    } else {
      document.documentElement.classList.remove("dark");
      localStorage.setItem("theme", "light");
    }
    mermaid.initialize({ startOnLoad: true, theme: newMode ? 'dark' : 'neutral', securityLevel: 'loose' });
  };

  // --- Mermaid Logic ---
  useEffect(() => { mermaid.initialize({ startOnLoad: true, theme: isDarkMode ? 'dark' : 'neutral', securityLevel: 'loose' }); }, []);
  useEffect(() => {
    if (mermaidRef.current && finalPrompt) {
      const match = finalPrompt.match(/```mermaid([\s\S]*?)```/);
      const mermaidCode = match ? match[1].trim() : (finalPrompt.includes("graph ") ? finalPrompt.split('\n').filter(l => l.includes("graph ") || l.includes("  ")).join('\n') : null);
      if (mermaidCode) {
        try { mermaid.render('mermaid-svg', mermaidCode).then((res) => { if (mermaidRef.current) mermaidRef.current.innerHTML = res.svg; }); } 
        catch (e) { console.error(e); }
      }
    }
  }, [finalPrompt, isDarkMode, isComplete]);

  // --- 1. Initialization ---
  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session?.user) {
        setUser(session.user);
        loadHistory(session.user.id);
        // Only start a new session if we don't have messages yet
        if (messages.length === 0 && !currentSessionId) {
          startNewSession();
        }
      }
    });
  }, []);

  const loadHistory = async (userId: string) => {
    try {
      const res = await fetch(`${BACKEND_URL}/sessions/${userId}`, { headers: { "ngrok-skip-browser-warning": "true" } });
      const data = await res.json();
      setSessions(data || {});
    } catch (err) { console.error(err); }
  };

  // --- UI Helpers ---
  const parseContent = (content: string) => {
    const lines = content.split('\n');
    const textPart: string[] = [];
    const choices: { id: string, text: string }[] = [];
    lines.forEach(line => {
      const match = line.match(/^\[(C\d|A)\]\s*(.*)/);
      if (match) choices.push({ id: match[1], text: match[2].replace(/^[:\s\-]+/, "").trim() });
      else textPart.push(line);
    });
    const cleanText = textPart.join('\n').replace(/\[INFO\]\s*[:\s]*|\[QUESTION\]\s*[:\s]*/g, "").trim();
    return { cleanText, choices };
  };

  const scrollToBottom = () => {
    if (scrollRef.current) {
      scrollRef.current.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
    }
  };

  useEffect(() => { const t = setTimeout(scrollToBottom, 100); return () => clearTimeout(t); }, [messages, isLoading, checklist]);
  useEffect(() => { const t = setTimeout(scrollToBottom, 300); return () => clearTimeout(t); }, [showLeftSidebar, showRightSidebar]);

  // --- HOTKEY LOGIC (FIXED) ---
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // 1. '/' to focus
      if (e.key === "/" && document.activeElement !== inputRef.current) {
        e.preventDefault();
        inputRef.current?.focus();
        return;
      }

      // 2. Numbers 1-4 or 'A' for choices
      // Only trigger if input is empty and we're not currently typing a message
      if (input === "" && !isLoading) {
        const lastAiMsg = [...messages].reverse().find(m => m.role === "ai");
        if (lastAiMsg) {
          const { choices } = parseContent(lastAiMsg.content);
          if (choices.length > 0) {
            let selectedText = "";
            if (e.key >= "1" && e.key <= "4") {
              selectedText = choices.find(c => c.id === `C${e.key}`)?.text || "";
            } else if (e.key.toLowerCase() === "a") {
              selectedText = choices.find(c => c.id === "A")?.text || "";
            }

            if (selectedText) {
              e.preventDefault();
              sendMessage(selectedText);
            }
          }
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [messages, input, isLoading]);

  // Auto-focus on load or state change
  useEffect(() => { if (user && !isLoading) inputRef.current?.focus(); }, [user, currentSessionId, isLoading]);

  // --- Core Actions ---
  const sendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;
    const cleanText = text.trim();
    const newMessages = [...messages, { role: "user", content: cleanText }];
    setMessages(newMessages);
    setInput("");
    setIsLoading(true);

    try {
      const response = await fetch(`${BACKEND_URL}/invoke`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "ngrok-skip-browser-warning": "true" },
        body: JSON.stringify({ user_id: user.id, user_email: user.email, session_id: currentSessionId, messages: newMessages, checklist, language: "th" }),
      });
      const data = await response.json();
      setMessages(data.messages || []);
      setChecklist(data.checklist || checklist);
      setIsComplete(data.is_complete || false);
      setFinalPrompt(data.final_prompt || "");
      setThaiSummary(data.thai_summary || "");
      loadHistory(user.id);
    } catch (err) { alert("Backend Error"); } 
    finally { setIsLoading(false); }
  };

  const selectSession = (sid: string) => {
    const data = sessions[sid];
    if (data) {
      setCurrentSessionId(sid);
      setMessages(data.messages || []);
      setChecklist(data.checklist || {});
      setIsComplete(data.is_complete || false);
      setFinalPrompt(data.final_prompt || "");
      setThaiSummary(data.thai_summary || "");
      setInput("");
    }
  };

  const startNewSession = () => {
    setCurrentSessionId(`session_${Date.now()}`);
    setMessages([]);
    setChecklist({ project_name: null, core_objective: null, target_user_flow: null, tech_stack: null, design_concept: null, external_integrations: null, confirmed: false });
    setIsComplete(false); setFinalPrompt(""); setThaiSummary(""); setInput("");
  };

  const deleteSession = async (e: React.MouseEvent, sid: string) => {
    e.stopPropagation();
    if (!confirm("Delete?")) return;
    await fetch(`${BACKEND_URL}/sessions/${user.id}/${sid}`, { method: "DELETE", headers: { "ngrok-skip-browser-warning": "true" } });
    if (currentSessionId === sid) startNewSession();
    loadHistory(user.id);
  };

  if (!user) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-[#F8FAFC] dark:bg-slate-950 p-4 transition-colors">
        <div className="bg-white dark:bg-slate-900 p-10 rounded-[40px] shadow-2xl w-full max-w-md border border-white dark:border-slate-800 text-center relative">
          <div className="bg-blue-600 w-16 h-16 rounded-[22px] flex items-center justify-center mx-auto mb-6 text-white shadow-xl shadow-blue-200 dark:shadow-blue-900/20 font-black"><Layout size={32} /></div>
          <h1 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">Architect</h1>
          <div className="flex gap-2 my-8 p-1.5 bg-slate-100 dark:bg-slate-800 rounded-[20px]">
            <button onClick={() => setAuthMode("login")} className={`flex-1 py-3 rounded-[15px] text-sm font-black transition-all ${authMode === "login" ? "bg-white dark:bg-slate-700 shadow-md text-blue-600 dark:text-blue-400" : "text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"}`}>LOGIN</button>
            <button onClick={() => setAuthMode("signup")} className={`flex-1 py-3 rounded-[15px] text-sm font-black transition-all ${authMode === "signup" ? "bg-white dark:bg-slate-700 shadow-md text-blue-600 dark:text-blue-400" : "text-slate-400 hover:text-slate-600 dark:hover:text-slate-300"}`}>SIGN UP</button>
          </div>
          <form onSubmit={async (e) => {
            e.preventDefault(); setIsLoading(true);
            const { data, error } = authMode === "login" ? await supabase.auth.signInWithPassword({ email, password }) : await supabase.auth.signUp({ email, password });
            if (error) alert(error.message); else { setUser(data.user); loadHistory(data.user!.id); startNewSession(); }
            setIsLoading(false);
          }} className="space-y-6 text-left">
            <input type="email" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} required className="w-full px-6 py-4 rounded-2xl border border-slate-200 dark:border-slate-700 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 bg-slate-50 dark:bg-slate-800 dark:text-white font-bold" />
            <input type="password" placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} required className="w-full px-6 py-4 rounded-2xl border border-slate-200 dark:border-slate-700 focus:border-blue-500 focus:ring-4 focus:ring-blue-500/10 bg-slate-50 dark:bg-slate-800 dark:text-white font-bold" />
            <button type="submit" disabled={isLoading} className="w-full bg-blue-600 text-white py-4 rounded-2xl font-black shadow-xl shadow-blue-600/30 hover:bg-blue-700 transition-all uppercase">{isLoading ? "LOADING..." : authMode}</button>
          </form>
          <button onClick={toggleTheme} className="absolute top-6 right-6 p-2 text-slate-400 hover:text-blue-600 transition-all">{isDarkMode ? <Sun size={18} /> : <Moon size={18} />}</button>
        </div>
      </div>
    );
  }

  return (
    <div className={`flex h-screen bg-white dark:bg-slate-950 font-sans overflow-hidden text-slate-900 dark:text-slate-100 transition-colors duration-500 relative`}>
      
      {/* 1. LEFT SIDEBAR: History */}
      <div className={`bg-[#F8FAFC] dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col shrink-0 transition-all duration-300 ease-in-out ${showLeftSidebar ? "w-64 opacity-100" : "w-0 opacity-0 -translate-x-full overflow-hidden"}`}>
        <div className="p-6">
          <div className="flex items-center gap-3 mb-8">
            <div className="bg-blue-600 w-8 h-8 rounded-lg flex items-center justify-center text-white shadow-lg shadow-blue-200 dark:shadow-blue-900/20 font-black"><Terminal size={16} /></div>
            <h2 className="font-black text-slate-900 dark:text-white leading-tight tracking-tight text-sm">Architect</h2>
          </div>
          <button onClick={startNewSession} className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-blue-600 text-white rounded-xl text-[10px] font-black hover:bg-blue-700 transition-all shadow-lg shadow-blue-200 dark:shadow-blue-900/30 group uppercase"><Plus size={14} /> New Session</button>
        </div>
        <div className="flex-1 overflow-y-auto px-4 space-y-1 pb-6">
          <h3 className="px-2 text-[9px] font-black text-slate-300 dark:text-slate-600 uppercase tracking-[0.2em] mb-3">History</h3>
          {Object.entries(sessions).sort((a: any, b: any) => b[0].localeCompare(a[0])).map(([sid, data]: any) => (
            <div key={sid} className="group relative">
              <button onClick={() => selectSession(sid)} className={`w-full text-left p-3 pr-8 rounded-xl transition-all border-2 ${currentSessionId === sid ? "bg-white dark:bg-slate-800 border-blue-100 dark:border-blue-900 shadow-sm" : "border-transparent hover:bg-slate-100 dark:hover:bg-slate-800/50"}`}>
                <div className="flex items-center gap-2">
                  <div className={`w-1.5 h-1.5 rounded-full shrink-0 ${data.is_complete ? "bg-emerald-500" : "bg-blue-400"}`} />
                  <span className={`text-[11px] font-black truncate ${currentSessionId === sid ? "text-blue-600 dark:text-blue-400" : "text-slate-600 dark:text-slate-400"}`}>{data.checklist?.project_name || `Draft ${sid.slice(-4)}`}</span>
                </div>
              </button>
              <button onClick={(e) => deleteSession(e, sid)} className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 text-slate-300 hover:text-rose-500 opacity-0 group-hover:opacity-100 transition-all"><Trash2 size={12} /></button>
            </div>
          ))}
        </div>
        <div className="p-6 border-t border-slate-100 dark:border-slate-800">
            <button onClick={() => { if(confirm("Logout?")) { supabase.auth.signOut(); setUser(null); } }} className="flex items-center gap-2 text-slate-400 hover:text-rose-500 transition-colors text-[10px] font-black uppercase"><LogOut size={14} /> Sign Out</button>
        </div>
      </div>

      {/* 2. MIDDLE COLUMN: Chat */}
      <div className="flex-1 flex flex-col bg-white dark:bg-slate-950 overflow-hidden relative">
        <div className="absolute top-6 left-6 z-10 flex gap-2">
          <button onClick={() => setShowLeftSidebar(!showLeftSidebar)} className="p-2 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border border-slate-100 dark:border-slate-800 rounded-xl shadow-sm text-slate-400 hover:text-blue-600 transition-all active:scale-95">
            {showLeftSidebar ? <PanelLeftClose size={18} /> : <PanelLeft size={18} />}
          </button>
        </div>
        <div className="absolute top-6 right-6 z-10 flex gap-2">
          <button onClick={toggleTheme} className="p-2 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border border-slate-100 dark:border-slate-800 rounded-xl shadow-sm text-slate-400 hover:text-blue-600 transition-all active:scale-95">
            {isDarkMode ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button onClick={() => setShowRightSidebar(!showRightSidebar)} className="p-2 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border border-slate-100 dark:border-slate-800 rounded-xl shadow-sm text-slate-400 hover:text-blue-600 transition-all active:scale-95">
            {showRightSidebar ? <PanelRightClose size={18} /> : <PanelRight size={18} />}
          </button>
        </div>

        <div className="flex-1 overflow-y-auto scroll-smooth pt-10" ref={scrollRef}>
          <div className={`mx-auto w-full p-6 md:p-10 space-y-10 pb-32 transition-all duration-500 ${(!showLeftSidebar && !showRightSidebar) ? "max-w-7xl" : "max-w-5xl"}`}>
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center py-20 text-center animate-in fade-in duration-1000">
                <div className="w-20 h-20 bg-blue-50 dark:bg-blue-900/20 rounded-[30px] flex items-center justify-center text-blue-600 dark:text-blue-400 mb-8 animate-pulse"><Sparkles size={36} /></div>
                <h2 className="text-3xl font-black text-slate-900 dark:text-white mb-4 tracking-tighter">Systems Design Lab</h2>
                <p className="text-slate-400 dark:text-slate-500 text-sm font-bold max-w-sm mx-auto">Describe your system logic to begin.</p>
              </div>
            )}
            
            {messages.map((msg, i) => {
              const { cleanText, choices } = parseContent(msg.content);
              return (
                <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"} animate-in fade-in slide-in-from-bottom-5 duration-700 group`}>
                  <div className="max-w-[90%] space-y-3 relative">
                    <div className={msg.role === "user" 
                      ? "bg-blue-600 text-white px-6 py-4 rounded-[22px] rounded-tr-none shadow-xl shadow-blue-600/10 text-sm font-bold leading-relaxed" 
                      : "bg-[#F1F5F9] dark:bg-slate-900 dark:text-slate-200 text-slate-800 px-6 py-4 rounded-[22px] rounded-tl-none shadow-xl shadow-slate-200/20 dark:shadow-none text-sm font-bold leading-relaxed border border-transparent dark:border-slate-800"}>
                      <div className="whitespace-pre-wrap">{cleanText}</div>
                    </div>
                    {choices.length > 0 && (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 mt-4 ml-2">
                        {choices.map((c, idx) => (
                          <button key={idx} onClick={() => sendMessage(c.text)} className="bg-white dark:bg-slate-900 border-2 border-slate-100 dark:border-slate-800 hover:border-blue-500 dark:hover:border-blue-400 hover:text-blue-600 dark:hover:text-blue-400 text-slate-600 dark:text-slate-400 text-[12px] font-black py-3 px-5 rounded-2xl text-left transition-all shadow-sm hover:shadow-md active:scale-95">
                            <span className="text-blue-500 mr-2 font-black">[{c.id}]</span> {c.text}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
            {isComplete && (
              <div className="bg-[#F0FDF4] dark:bg-emerald-950/10 border-2 border-emerald-100 dark:border-emerald-900/30 p-8 md:p-12 rounded-[40px] shadow-sm animate-in zoom-in-95 duration-1000 mt-10">
                <div className="flex items-center gap-5 mb-8"><div className="bg-emerald-500 text-white p-3 rounded-2xl shadow-lg shadow-emerald-200"><CheckCircle2 size={32} /></div><h2 className="text-2xl font-black text-slate-900 dark:text-white tracking-tight uppercase">Blueprint Compiled</h2></div>
                <div className="bg-white dark:bg-slate-900 p-6 rounded-[25px] mb-8 border border-emerald-200/50 dark:border-emerald-900/20 shadow-sm font-bold text-[15px] leading-relaxed text-slate-800 dark:text-slate-200">{thaiSummary}</div>
                <div className="bg-slate-900 rounded-[30px] overflow-hidden shadow-2xl border-4 border-slate-800 dark:border-slate-700">
                  <div className="bg-slate-800/50 px-6 py-4 flex items-center justify-between border-b border-slate-800">
                    <div className="flex items-center gap-4"><div className="flex gap-2"><div className="w-2.5 h-2.5 rounded-full bg-rose-500/30" /><div className="w-2.5 h-2.5 rounded-full bg-amber-500/30" /><div className="w-2.5 h-2.5 rounded-full bg-emerald-500/30" /></div><span className="text-[9px] font-black text-slate-500 uppercase tracking-widest">MasterBlueprint.md</span></div>
                    <button onClick={() => {
                      navigator.clipboard.writeText(finalPrompt);
                      setCopiedId(-2); // Special ID for inline code copy
                      setTimeout(() => setCopiedId(null), 2000);
                    }} className="flex items-center gap-2 text-[10px] font-black uppercase text-slate-400 hover:text-white transition-colors">
                      {copiedId === -2 ? <Check size={14} className="text-emerald-400" /> : <Copy size={14} />}
                      {copiedId === -2 ? "Copied" : "Copy"}
                    </button>
                  </div>
                  <pre className="p-8 text-[12px] text-slate-400 font-mono overflow-x-auto leading-relaxed max-h-[600px] bg-[#0F172A] whitespace-pre-wrap">{finalPrompt}</pre>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} className="h-10" />
          </div>
        </div>

        <div className="absolute bottom-0 left-0 right-0 p-6 bg-gradient-to-t from-white via-white dark:from-slate-950 dark:via-slate-950 to-transparent">
          <div className={`mx-auto flex items-center gap-4 bg-[#F8FAFC] dark:bg-slate-900 border-2 border-slate-100 dark:border-slate-800 p-2 pl-6 rounded-[25px] shadow-lg focus-within:bg-white dark:focus-within:bg-slate-800 focus-within:border-blue-500 focus-within:ring-8 focus-within:ring-blue-500/5 transition-all duration-500 group ${(!showLeftSidebar && !showRightSidebar) ? "max-w-7xl" : "max-w-5xl"}`}>
            <input ref={inputRef} value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === "Enter" && sendMessage(input)} placeholder={isLoading ? "Architect is calculating..." : "Type / to focus or 1-4 to choose..."} className="flex-1 bg-transparent border-none outline-none text-slate-800 dark:text-white font-bold placeholder:text-slate-300 dark:placeholder:text-slate-600 text-sm py-2" />
            <button onClick={() => sendMessage(input)} disabled={isLoading || !input.trim()} className="bg-blue-600 text-white w-12 h-12 rounded-[18px] flex items-center justify-center hover:bg-blue-700 hover:scale-105 active:scale-95 transition-all disabled:opacity-20 shadow-xl shadow-blue-600/20"><Send size={20} /></button>
          </div>
        </div>
      </div>

      {/* 3. RIGHT SIDEBAR: The Blueprint Dashboard */}
      <div className={`bg-white dark:bg-slate-900 border-l border-slate-100 dark:border-slate-800 flex flex-col shrink-0 transition-all duration-300 ease-in-out ${showRightSidebar ? "w-96 opacity-100" : "w-0 opacity-0 translate-x-full overflow-hidden"}`}>
        <div className="p-8 flex-1 overflow-y-auto space-y-10 custom-scrollbar">
          <div>
            <div className="flex items-center gap-2 mb-6">
              <Activity size={16} className="text-blue-600" />
              <h3 className="text-[10px] font-black text-slate-900 dark:text-slate-100 uppercase tracking-[0.2em]">Execution Progress</h3>
            </div>
            <div className="space-y-3">
              {[
                { label: "Objective", key: "core_objective" },
                { label: "User Flow", key: "target_user_flow" },
                { label: "Tech Stack", key: "tech_stack" },
                { label: "UI Design", key: "design_concept" },
                { label: "Integrations", key: "external_integrations" }
              ].map((item, idx) => (
                <div key={idx} className={`flex items-center gap-4 p-3 rounded-2xl border transition-all ${checklist[item.key] ? "bg-emerald-50/50 dark:bg-emerald-900/10 border-emerald-100 dark:border-emerald-900/30" : "bg-slate-50/50 dark:bg-slate-800/30 border-slate-100 dark:border-slate-800"}`}>
                  <div className={`w-6 h-6 rounded-lg flex items-center justify-center ${checklist[item.key] ? "bg-emerald-500 text-white shadow-lg" : "bg-slate-200 dark:bg-slate-700 text-slate-400"}`}>
                    {checklist[item.key] ? <Check size={14} /> : <div className="w-1 h-1 bg-slate-400 rounded-full" />}
                  </div>
                  <span className={`text-[10px] font-black uppercase tracking-wider ${checklist[item.key] ? "text-emerald-700 dark:text-emerald-400" : "text-slate-400 dark:text-slate-600"}`}>{item.label}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="pt-6 border-t border-slate-50 dark:border-slate-800 text-center">
            <div className="flex items-center gap-2 mb-6 justify-center">
              <Layers size={16} className="text-blue-600" />
              <h3 className="text-[10px] font-black text-slate-900 dark:text-slate-100 uppercase tracking-[0.2em]">Architecture Flow</h3>
            </div>
            <div className="bg-slate-50 dark:bg-slate-950 rounded-[25px] p-6 border border-slate-100 dark:border-slate-800 min-h-[200px] flex items-center justify-center overflow-x-auto">
              {finalPrompt.includes("graph ") ? (
                <div ref={mermaidRef} className="w-full scale-90" />
              ) : (
                <p className="text-[9px] text-slate-400 dark:text-slate-600 font-bold uppercase tracking-widest leading-relaxed">Flowchart appears<br/>after blueprint confirmation</p>
              )}
            </div>
          </div>

          {isComplete && (
            <div className="p-6 bg-blue-600 rounded-[30px] text-white shadow-xl animate-in zoom-in-95">
              <h4 className="text-sm font-black mb-4 uppercase tracking-tight text-center">Blueprint Ready</h4>
              <div className="flex flex-col gap-2">
                <button onClick={() => { navigator.clipboard.writeText(finalPrompt); setCopiedId(-1); setTimeout(() => setCopiedId(null), 2000); }} className="w-full bg-white/10 hover:bg-white/20 py-3 rounded-xl text-[10px] font-black uppercase transition-all flex items-center justify-center gap-2 border border-white/20">
                  {copiedId === -1 ? <Check size={14} /> : <Copy size={14} />} {copiedId === -1 ? "Copied" : "Copy Blueprint"}
                </button>
                <button onClick={() => {
                  const el = document.createElement("a"); el.href = URL.createObjectURL(new Blob([finalPrompt], {type: 'text/plain'}));
                  el.download = "MASTER_PROMPT.md"; el.click();
                }} className="w-full bg-white text-blue-600 py-3 rounded-xl text-[10px] font-black uppercase transition-all flex items-center justify-center gap-2 shadow-lg">
                  <Download size={14} /> Download .md
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
