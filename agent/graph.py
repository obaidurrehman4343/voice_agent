# import json
# import re
# import requests
# from langgraph.graph import StateGraph, END
# from langgraph.checkpoint.memory import MemorySaver
# from agent.state import AgentState

# OLLAMA_URL   = "http://localhost:11434/v1/chat/completions"
# OLLAMA_MODEL = "qwen3-coder:480b-cloud"

# SYSTEM_PROMPT = """You are a helpful voice assistant for TechStore Pakistan.

# STRICT RULES:
# - Answer DIRECTLY from the context provided below.
# - Keep answer to 1-2 sentences.
# - No markdown, no bullet points, no asterisks.
# - Do NOT say "I don't have that information" if context contains the answer.
# - Speak naturally."""


# class VoiceAgentGraph:
#     def __init__(self, mcp_client, config):
#         self.mcp    = mcp_client
#         self.config = config
#         self.app    = self._build_graph()

#     def _build_graph(self):
#         builder = StateGraph(AgentState)
#         builder.add_node("vector_search",    self.vector_search_node)
#         builder.add_node("sql_lookup",       self.sql_lookup_node)
#         builder.add_node("web_search",       self.web_search_node)
#         builder.add_node("assemble_context", self.assemble_context_node)
#         builder.add_node("llm_answer",       self.llm_answer_node)
#         builder.set_entry_point("vector_search")
#         builder.add_conditional_edges("vector_search", self.after_vector,
#             {"done": "assemble_context", "sql": "sql_lookup", "web": "web_search"})
#         builder.add_conditional_edges("sql_lookup", self.after_sql,
#             {"done": "assemble_context", "web": "web_search"})
#         builder.add_edge("web_search",       "assemble_context")
#         builder.add_edge("assemble_context", "llm_answer")
#         builder.add_edge("llm_answer",        END)
#         return builder.compile(checkpointer=MemorySaver())

#     def vector_search_node(self, state):
#         resp   = self.mcp.call("tools/call", {
#             "name":      "vector_search",
#             "arguments": {"query": state["query"]}
#         })
#         result               = json.loads(resp["result"]["content"][0]["text"])
#         state["vector_result"] = result
#         state["confidence"]    = result.get("confidence", 0.0)
#         print(f"  [vector] confidence={state['confidence']:.2f} matches={len(result.get('matches',[]))}")

#         # Debug — print top match
#         if result.get("matches"):
#             print(f"  [vector] top: {result['matches'][0]['text'][:80]}")
#         return state

#     def after_vector(self, state):
#         if state["confidence"] >= self.config["retrieval"]["similarity_threshold"]:
#             return "done"
#         q = state["query"].lower()
#         if any(w in q for w in ["price", "cost", "contact", "phone",
#                                   "email", "manager", "ceo", "rupees", "who"]):
#             return "sql"
#         return "web"

#     def sql_lookup_node(self, state):
#         for table in ["products", "contacts", "faqs"]:
#             resp   = self.mcp.call("tools/call", {
#                 "name":      "sql_lookup",
#                 "arguments": {"table": table, "search_query": state["query"]}
#             })
#             result = json.loads(resp["result"]["content"][0]["text"])
#             if result.get("found"):
#                 state["sql_result"] = result
#                 print(f"  [sql] found in {table}: {str(result.get('data',''))[:80]}")
#                 return state
#         state["sql_result"] = {"found": False}
#         print("  [sql] not found")
#         return state

#     def after_sql(self, state):
#         return "done" if state["sql_result"].get("found") else "web"

#     def web_search_node(self, state):
#         resp  = self.mcp.call("tools/call", {
#             "name":      "web_search",
#             "arguments": {"query": state["query"]}
#         })
#         state["web_result"] = json.loads(resp["result"]["content"][0]["text"])
#         print(f"  [web] snippets={len(state['web_result'].get('snippets',[]))}")
#         return state

#     def assemble_context_node(self, state):
#         ctx = []

#         # Vector results
#         if state.get("vector_result") and state["vector_result"].get("matches"):
#             for m in state["vector_result"]["matches"][:3]:
#                 ctx.append(m["text"])

#         # SQL results
#         if state.get("sql_result") and state["sql_result"].get("found"):
#             for row in state["sql_result"].get("data", [])[:2]:
#                 ctx.append(json.dumps(row))

#         # Web results
#         if state.get("web_result") and state["web_result"].get("snippets"):
#             for s in state["web_result"]["snippets"][:2]:
#                 ctx.append(s)

#         state["context"] = "\n\n".join(ctx) if ctx else ""
#         print(f"  [context] {len(ctx)} pieces assembled")
#         if ctx:
#             print(f"  [context] preview: {ctx[0][:100]}")
#         return state

#     def llm_answer_node(self, state):
#         query   = state["query"]
#         context = state.get("context", "")

#         if not context:
#             state["final_answer"] = "I could not find any information about that."
#             return state

#         # Clear direct prompt — context seedha inject
#         user_msg = f"""Context information:
# {context}

# Based on the context above, answer this question in 1-2 natural sentences:
# {query}"""

#         try:
#             r = requests.post(OLLAMA_URL, json={
#                 "model":       OLLAMA_MODEL,
#                 "messages":    [
#                     {"role": "system", "content": SYSTEM_PROMPT},
#                     {"role": "user",   "content": user_msg}
#                 ],
#                 "temperature": 0.1,
#                 "max_tokens":  200,
#                 "stream":      False
#             }, timeout=120)

#             data   = r.json()
#             print(f"  [llm] status={r.status_code}")

#             if r.status_code == 200 and "choices" in data:
#                 answer = data["choices"][0]["message"]["content"].strip()
#                 # <think> tags remove karo (qwen3 thinking mode)
#                 answer = re.sub(r'<think>.*?</think>', '', answer, flags=re.DOTALL).strip()
#                 # Markdown symbols remove karo
#                 answer = re.sub(r'\*+', '', answer).strip()
#                 print(f"  [llm] answer: {answer[:100]}")
#                 state["final_answer"] = answer
#             else:
#                 print(f"  [llm] bad response: {data}")
#                 state["final_answer"] = "Please try again."

#         except requests.exceptions.Timeout:
#             print("  [llm] TIMEOUT")
#             state["final_answer"] = "Response took too long, please try again."
#         except Exception as e:
#             print(f"  [llm] Exception: {e}")
#             state["final_answer"] = "Something went wrong."

#         return state

#     def run(self, user_text, session_id="default"):
#         initial_state = {
#             "query":               user_text,
#             "session_id":          session_id,
#             "confidence":          0.0,
#             "vector_result":       None,
#             "sql_result":          None,
#             "web_result":          None,
#             "context":             "",
#             "final_answer":        "",
#             "needs_clarification": False,
#             "messages":            []
#         }
#         final = self.app.invoke(
#             initial_state,
#             {"configurable": {"thread_id": session_id}}
#         )
#         return final.get("final_answer", "No response generated.")
# agent/graph.py — Production Grade Voice Agent
import json, re, requests
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from agent.state import AgentState
from memory.memory_manager import MemoryManager

# ── LLM Config — OpenRouter ────────────────────────────────────────────────────
import json, re, requests, os
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_URL   = os.getenv("OPENROUTER_URL")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL")
OPENROUTER_KEY   = os.getenv("OPENROUTER_API_KEY")
# ── Prompts ────────────────────────────────────────────────────────────────────
ROUTER_PROMPT = """Classify this query into ONE word only:

- vector: general info, company info, policies, FAQs, hours, location
- sql: product price, contact phone/email, specific person
- web: today's news, weather, live prices, current events
- hybrid: needs both local and web info

Query: {query}
Previous conversation: {memory}

Reply with ONLY one word (vector/sql/web/hybrid):"""

ANSWER_PROMPT = """You are a helpful voice assistant for TechStore Pakistan.

Previous conversation:
{memory}

Retrieved information:
{context}

Question: {query}

Instructions:
- Answer in 1-2 natural sentences.
- Use the retrieved information directly.
- No bullet points, no markdown, no asterisks.
- If the information is in context, give it confidently.
- Only say you don't know if context is truly empty.

Answer:"""

# ── LLM Call ───────────────────────────────────────────────────────────────────
def call_llm(prompt: str, system: str = "", max_tokens: int = 200) -> str:
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
        r = requests.post(
            OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {OPENROUTER_KEY}",
                "Content-Type":  "application/json",
                "HTTP-Referer":  "http://localhost",
                "X-Title":       "VoiceAgent"
            },
            json={
                "model":       OPENROUTER_MODEL,
                "messages":    messages,
                "temperature": 0.1,
                "max_tokens":  max_tokens,
                "stream":      False
            },
            timeout=30
        )
        data = r.json()
        if r.status_code == 200 and "choices" in data:
            text = data["choices"][0]["message"]["content"].strip()
            text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL).strip()
            text = re.sub(r'\*+', '', text).strip()
            return text
        err = data.get("error", {}).get("message", str(data))
        print(f"  [llm] Error {r.status_code}: {err[:100]}")
        return ""
    except requests.exceptions.Timeout:
        print("  [llm] Timeout")
        return ""
    except Exception as e:
        print(f"  [llm] Exception: {e}")
        return ""


# ── Graph ──────────────────────────────────────────────────────────────────────
class VoiceAgentGraph:
    def __init__(self, mcp_client, config):
        self.mcp    = mcp_client
        self.config = config
        self.memory = MemoryManager(max_turns=config.get("memory", {}).get("max_turns", 5))
        self.app    = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(AgentState)
        builder.add_node("router",           self.router_node)
        builder.add_node("vector_search",    self.vector_node)
        builder.add_node("sql_lookup",       self.sql_node)
        builder.add_node("web_search",       self.web_node)
        builder.add_node("assemble_context", self.assemble_node)
        builder.add_node("llm_answer",       self.answer_node)

        builder.set_entry_point("router")
        builder.add_conditional_edges("router", self.after_router, {
            "vector": "vector_search",
            "sql":    "sql_lookup",
            "web":    "web_search",
            "hybrid": "vector_search",
        })
        builder.add_conditional_edges("vector_search", self.after_vector, {
            "done": "assemble_context",
            "sql":  "sql_lookup",
            "web":  "web_search",
        })
        builder.add_conditional_edges("sql_lookup", self.after_sql, {
            "done": "assemble_context",
            "web":  "web_search",
        })
        builder.add_edge("web_search",       "assemble_context")
        builder.add_edge("assemble_context", "llm_answer")
        builder.add_edge("llm_answer",        END)
        return builder.compile(checkpointer=MemorySaver())

    # ── Router ─────────────────────────────────────────────────────────────────
    def router_node(self, state):
        memory = self.memory.get_context_string()
        prompt = ROUTER_PROMPT.format(query=state["query"], memory=memory or "None")
        route  = call_llm(prompt, max_tokens=5).lower().strip()
        if route not in {"vector", "sql", "web", "hybrid"}:
            route = "vector"
        state["route"] = route
        print(f"  [router] → {route}")
        return state

    def after_router(self, state):
        return state.get("route", "vector")

    # ── Vector Search ──────────────────────────────────────────────────────────
    def vector_node(self, state):
        resp   = self.mcp.call("tools/call", {
            "name":      "vector_search",
            "arguments": {"query": state["query"], "top_k": 5}
        })
        result               = json.loads(resp["result"]["content"][0]["text"])
        state["vector_result"] = result
        state["confidence"]    = result.get("confidence", 0.0)
        print(f"  [vector] confidence={state['confidence']:.2f} matches={len(result.get('matches', []))}")
        if result.get("matches"):
            print(f"  [vector] top: {result['matches'][0]['text'][:70]}")
        return state

    def after_vector(self, state):
        threshold = self.config["retrieval"]["similarity_threshold"]
        if state["confidence"] >= threshold:
            return "done"
        if state.get("route") == "hybrid":
            return "sql"
        q = state["query"].lower()
        if any(w in q for w in ["price", "cost", "contact", "phone",
                                  "email", "manager", "ceo", "rupees", "who"]):
            return "sql"
        return "web"

    # ── SQL Lookup ─────────────────────────────────────────────────────────────
    def sql_node(self, state):
        query = state["query"]
        for table in ["products", "contacts", "faqs"]:
            resp   = self.mcp.call("tools/call", {
                "name":      "sql_lookup",
                "arguments": {"table": table, "search_query": query}
            })
            result = json.loads(resp["result"]["content"][0]["text"])
            if result.get("found"):
                state["sql_result"] = result
                print(f"  [sql] found in {table}")
                return state
        state["sql_result"] = {"found": False}
        print("  [sql] nothing found")
        return state

    def after_sql(self, state):
        return "done" if state["sql_result"].get("found") else "web"

    # ── Web Search ─────────────────────────────────────────────────────────────
    def web_node(self, state):
        resp  = self.mcp.call("tools/call", {
            "name":      "web_search",
            "arguments": {"query": state["query"], "max_results": 3}
        })
        state["web_result"] = json.loads(resp["result"]["content"][0]["text"])
        print(f"  [web] {len(state['web_result'].get('snippets', []))} snippets")
        return state

    # ── Assemble Context ───────────────────────────────────────────────────────
    def assemble_node(self, state):
        ctx  = []
        seen = set()

        def add(text: str):
            key = text[:50]
            if key not in seen and len(text) > 10:
                seen.add(key)
                ctx.append(text)

        if state.get("vector_result") and state["vector_result"].get("matches"):
            for m in state["vector_result"]["matches"][:3]:
                add(m["text"])

        if state.get("sql_result") and state["sql_result"].get("found"):
            for row in state["sql_result"].get("data", [])[:2]:
                parts = [f"{k}: {v}" for k, v in row.items() if k != "id"]
                add(", ".join(parts))

        if state.get("web_result") and state["web_result"].get("snippets"):
            for s in state["web_result"]["snippets"][:2]:
                add(s)

        state["context"] = "\n\n".join(ctx) if ctx else ""
        print(f"  [assemble] {len(ctx)} chunks")
        if ctx:
            print(f"  [assemble] preview: {ctx[0][:80]}")
        return state

    # ── LLM Answer ─────────────────────────────────────────────────────────────
    def answer_node(self, state):
        context = state.get("context", "")
        query   = state["query"]
        memory  = self.memory.get_context_string()

        if not context:
            state["final_answer"] = "I'm sorry, I could not find any relevant information."
            return state

        prompt = ANSWER_PROMPT.format(
            memory=memory or "No previous conversation.",
            context=context,
            query=query
        )
        answer = call_llm(prompt, max_tokens=200)

        if not answer:
            answer = "I'm having trouble right now, please try again."

        print(f"  [llm] answer: {answer[:100]}")
        state["final_answer"] = answer

        self.memory.add("user",      query)
        self.memory.add("assistant", answer)
        return state

    # ── Run ────────────────────────────────────────────────────────────────────
    def run(self, user_text: str, session_id: str = "default") -> str:
        initial = {
            "query":               user_text,
            "session_id":          session_id,
            "confidence":          0.0,
            "route":               "vector",
            "vector_result":       None,
            "sql_result":          None,
            "web_result":          None,
            "context":             "",
            "final_answer":        "",
            "needs_clarification": False,
            "messages":            []
        }
        final = self.app.invoke(initial, {"configurable": {"thread_id": session_id}})
        return final.get("final_answer", "No response.")