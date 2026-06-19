# memory/memory_manager.py
"""
Conversational Memory:
  - Last N turns store karo
  - Context injection ke liye format karo
"""

from collections import deque
from typing import List, Dict

class MemoryManager:
    def __init__(self, max_turns: int = 5):
        self.max_turns = max_turns
        self.history: deque = deque(maxlen=max_turns)

    def add(self, role: str, content: str):
        self.history.append({"role": role, "content": content})

    def get_messages(self) -> List[Dict]:
        return list(self.history)

    def get_context_string(self) -> str:
        if not self.history:
            return ""
        lines = []
        for h in self.history:
            prefix = "User" if h["role"] == "user" else "Assistant"
            lines.append(f"{prefix}: {h['content']}")
        return "\n".join(lines)

    def clear(self):
        self.history.clear()