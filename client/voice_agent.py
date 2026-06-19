# client/voice_agent.py
import subprocess, sys, json, uuid, time, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.graph import VoiceAgentGraph
from speech.stt  import listen_from_mic
from speech.tts  import speak
from config_loader import load_config
from retrieval.indexer import index_all


class MCPClient:
    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "mcp_server.server"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, bufsize=1
        )
        time.sleep(0.5)

    def call(self, method, params=None):
        req = {"id": str(uuid.uuid4()), "method": method}
        if params:
            req["params"] = params
        self.proc.stdin.write(json.dumps(req) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("MCP server stopped")
        return json.loads(line)

    def stop(self):
        self.proc.terminate()


def main():
    config = load_config()

    print("Indexing knowledge base...")
    index_all()

    mcp   = MCPClient()
    agent = VoiceAgentGraph(mcp, config)

    print("\nVoice Agent Ready. Speak now.")
    speak("Hello! I am your intelligent assistant. Ask me anything.")

    while True:
        query = listen_from_mic()
        if not query:
            continue
        if any(w in query.lower() for w in ["exit", "quit", "stop", "goodbye"]):
            speak("Goodbye! Have a great day.")
            break

        answer = agent.run(query, session_id="user")
        print(f"Answer: {answer}")
        speak(answer)

    mcp.stop()


if __name__ == "__main__":
    main()