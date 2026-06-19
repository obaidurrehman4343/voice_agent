# agent/state.py
from typing import List, Dict, Any, Optional
from langgraph.graph import MessagesState

class AgentState(MessagesState):
    # Core
    query:           str
    session_id:      str

    # Retrieval results
    vector_result:   Optional[Dict]
    sql_result:      Optional[Dict]
    web_result:      Optional[Dict]

    # Assembled
    context:         str
    route:           str          # "vector", "sql", "web", "hybrid"
    confidence:      float

    # Output
    final_answer:    str
    needs_clarification: bool