from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from app import llm, tools

class S(TypedDict):
    task: str
    guidance: str
    memories: List[str]
    notes: List[str]
    next: str
    instruction: str
    answer: str
    reason: str
    steps: int

def supervisor(s):
    steps = s["steps"] + 1
    if steps > 6 and s["notes"]:
        return {"next": "writer", "steps": steps, "instruction": "Write the final answer now."}
    system = ("You are a supervisor agent. Delegate to one worker per turn:\n"
              "- researcher: looks up facts (Wikipedia search or fetch a URL)\n"
              "- analyst: does arithmetic with a calculator\n"
              "- writer: writes the final answer once enough notes exist\n"
              "- escalate: ONLY if the task is impossible, unsafe or too ambiguous without a human\n"
              'Return JSON: {"next":"researcher|analyst|writer|escalate","instruction":"...","reason":"..."}')
    user = (f"TASK: {s['task']}\nHUMAN GUIDANCE: {s['guidance'] or 'none'}\n"
            f"RELEVANT PAST MEMORY: {s['memories'] or 'none'}\n"
            f"NOTES SO FAR: {s['notes'] or 'none'}")
    d = llm.chat_json(system, user)
    nxt = d.get("next", "writer")
    if nxt not in ("researcher", "analyst", "writer", "escalate"):
        nxt = "writer"
    return {"next": nxt, "instruction": d.get("instruction", s["task"]),
            "reason": d.get("reason", ""), "steps": steps}

def researcher(s):
    d = llm.chat_json(
        'Pick a tool. Return JSON {"tool":"wiki_search|fetch_url","arg":"..."}. '
        "wiki_search takes a short query; fetch_url takes a full URL.",
        f"Instruction: {s['instruction']}\nTask: {s['task']}")
    tool, arg = d.get("tool", "wiki_search"), d.get("arg", s["task"])
    res = tools.fetch_url(arg) if tool == "fetch_url" else tools.wiki_search(arg)
    return {"notes": s["notes"] + [f"[researcher:{tool}({arg})] {res}"]}

def analyst(s):
    d = llm.chat_json(
        'Return JSON {"expression":"<python arithmetic using numbers and + - * / ** % only>"}',
        f"Instruction: {s['instruction']}\nNotes: {s['notes']}")
    expr = str(d.get("expression", "0"))
    return {"notes": s["notes"] + [f"[analyst] {expr} = {tools.calculator(expr)}"]}

def writer(s):
    ans = llm.chat(
        "You are the writer agent. Answer the task clearly using ONLY the notes and "
        "memory plus common knowledge. Be concise and honest about uncertainty.",
        f"TASK: {s['task']}\nGUIDANCE: {s['guidance'] or 'none'}\n"
        f"MEMORY: {s['memories']}\nNOTES: {s['notes']}")
    return {"answer": ans}

def escalate(s):
    return {"reason": s.get("reason") or "Supervisor requested human review"}

def build():
    g = StateGraph(S)
    for name, fn in [("supervisor", supervisor), ("researcher", researcher),
                     ("analyst", analyst), ("writer", writer), ("escalate", escalate)]:
        g.add_node(name, fn)
    g.set_entry_point("supervisor")
    g.add_conditional_edges("supervisor", lambda s: s["next"], {
        "researcher": "researcher", "analyst": "analyst",
        "writer": "writer", "escalate": "escalate"})
    g.add_edge("researcher", "supervisor")
    g.add_edge("analyst", "supervisor")
    g.add_edge("writer", END)
    g.add_edge("escalate", END)
    return g.compile()

graph = build()
