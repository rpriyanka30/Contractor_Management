"""
Agentic layer: a tool-calling LLM agent built on top of the deterministic
compliance rule engine in rules.py.
 
Design choice (this is the differentiator you can explain to anyone who
asks about the AI in this project):
- The LLM never decides compliance itself. It can only call tools that
  run the deterministic rule engine in rules.py, then reason about and
  explain those results in natural language. A compliance system that
  lets an LLM freely "decide" whether a permit is valid is a liability -
  dates and status codes should be checked in code, not guessed by a
  model. The agent's job is orchestration and explanation, not judgment.
- Runs 100% locally and free via Ollama (https://ollama.com) - no API
  key, no per-token cost, no data leaving your machine.
"""
 
import json
 
import ollama
 
import rules
 
MODEL = "llama3.1"  # any tool-capable local model works, e.g. "qwen2.5:7b-instruct"
 
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_contractor",
            "description": (
                "Get the full access-readiness checklist for one contractor by ID "
                "(training, permits, insurance, toolbox talk, score, expiry risk)."
            ),
            "parameters": {
                "type": "object",
                "properties": {"contractor_id": {"type": "string", "description": "e.g. C001"}},
                "required": ["contractor_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_contractor_by_name",
            "description": "Look up contractor_id(s) from a (partial) name.",
            "parameters": {
                "type": "object",
                "properties": {"name_fragment": {"type": "string"}},
                "required": ["name_fragment"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_by_status",
            "description": "List all contractors with a given site-access status.",
            "parameters": {
                "type": "object",
                "properties": {"status": {"type": "string", "enum": ["CLEARED", "NOT CLEARED"]}},
                "required": ["status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_expiring_soon",
            "description": (
                "List contractors whose training/permit/insurance will expire within N "
                "days, even if currently cleared. Useful for proactive renewal planning."
            ),
            "parameters": {
                "type": "object",
                "properties": {"days": {"type": "integer", "description": "Lookahead window in days, default 14"}},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "site_summary",
            "description": "Aggregate compliance stats for one site, or all sites if none given.",
            "parameters": {
                "type": "object",
                "properties": {"site": {"type": "string"}},
                "required": [],
            },
        },
    },
]
 
TOOL_IMPL = {
    "check_contractor": lambda **kw: rules.evaluate_contractor(kw["contractor_id"]),
    "find_contractor_by_name": lambda **kw: rules.find_contractor_by_name(kw["name_fragment"]),
    "list_by_status": lambda **kw: rules.list_by_status(kw["status"]),
    "list_expiring_soon": lambda **kw: rules.list_expiring_soon(kw.get("days", 14)),
    "site_summary": lambda **kw: rules.site_summary(kw.get("site")),
}
 
SYSTEM_PROMPT = """You are a contractor site-access compliance assistant for an oil, gas \
and mining operator. You have tools that query a deterministic compliance rule engine - \
the tool outputs are ground truth and you must never contradict, soften, or override \
them. Always call a tool before answering any question about a specific contractor, \
site, or compliance status; never guess. Be concise, cite contractor IDs, and clearly \
state CLEARED / NOT CLEARED plus the reasons. If asked something the tools can't \
answer, say so plainly."""
 
 
def is_ollama_available():
    try:
        ollama.list()
        return True
    except Exception:
        return False
 
 
def run_agent(user_message, history=None, model=MODEL, max_hops=5):
    """
    One turn of the agent loop.
    `history` is a list of prior {"role": ..., "content": ...} dicts
    (assistant/user turns only, no system prompt, no tool turns).
    Returns (reply_text, updated_history, tool_trace).
    """
    history = history or []
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history + [
        {"role": "user", "content": user_message}
    ]
 
    tool_trace = []
 
    for _ in range(max_hops):
        try:
            response = ollama.chat(model=model, messages=messages, tools=TOOLS)
        except Exception as e:  # noqa: BLE001 - Ollama may be down, model missing, etc.
            reply = (
                f"The agent couldn't reach Ollama ({e}). Make sure `ollama serve` is "
                f"running and that you've pulled a tool-capable model, e.g. "
                f"`ollama pull {model}`."
            )
            history = history + [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": reply},
            ]
            return reply, history, tool_trace
 
        msg = response["message"]
        messages.append(msg)
 
        tool_calls = msg.get("tool_calls")
        if not tool_calls:
            reply = msg.get("content", "")
            history = history + [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": reply},
            ]
            return reply, history, tool_trace
 
        for call in tool_calls:
            name = call["function"]["name"]
            args = call["function"].get("arguments", {}) or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            try:
                result = TOOL_IMPL[name](**args)
            except Exception as e:  # noqa: BLE001 - surface any tool error to the model
                result = {"error": str(e)}
            tool_trace.append({"tool": name, "args": args, "result": result})
            messages.append({"role": "tool", "content": json.dumps(result, default=str)})
 
    fallback = "I gathered the compliance data but couldn't finalize a response - please rephrase your question."
    history = history + [
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": fallback},
    ]
    return fallback, history, tool_trace
 
 
if __name__ == "__main__":
    # Quick manual test from the command line: python agent.py
    if not is_ollama_available():
        print("Ollama is not running. Start it with `ollama serve` and pull a model, "
              "e.g. `ollama pull llama3.1`.")
    else:
        h = []
        print("Contractor Compliance Agent (type 'exit' to quit)")
        while True:
            q = input("\nYou: ")
            if q.strip().lower() in {"exit", "quit"}:
                break
            reply, h, trace = run_agent(q, h)
            print("\nAgent:", reply)
