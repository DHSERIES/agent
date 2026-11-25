import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from tool_bags.tool_call_middleware import tool_call_helper
from tool_bags.tools_v5 import TOOLS_SCHEMA

load_dotenv()
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=60, max_retries=3)

MODEL = "gpt-6-luna"
MAX_TOOL_ROUNDS = 30
MAX_TOOL_OUTPUT_CHARS = 20_000


# ----- helpers -----
def load_system_message():
    try:
        with open("systems.md", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "You are a helpful assistant."


def ask_model(messages,**tools):
    response = client.chat.completions.create(
        model=MODEL, messages=messages, tools=TOOLS_SCHEMA, reasoning_effort='none'
    )
    return response.choices[0].message


def run_tool(call):
    """Run one tool call and return a string for the 'tool' message."""
    try:
        result = tool_call_helper(call)
        content = json.dumps(result, default=str, allow_nan=False)
    except Exception as e:
        content = json.dumps({
            "success": False,
            "error": f"{type(e).__name__}: {e}. Check whether the action happened before retrying.",
        })
    print(f"[Tool] {call.function.name}")
    return content[:MAX_TOOL_OUTPUT_CHARS]


# ----- agent -----
class Agent:
    def __init__(self):
        self.messages = [{"role": "system", "content": load_system_message()}]

    def chat(self, user_message):
        checkpoint = len(self.messages)
        self.messages.append({"role": "user", "content": user_message})
        try:
            for _ in range(MAX_TOOL_ROUNDS):
                message = ask_model(self.messages)

                if not message.tool_calls:
                    reply = message.content or ""
                    self.messages.append({"role": "assistant", "content": reply})
                    return reply

                self.messages.append(message.model_dump(exclude_none=True))
                for call in message.tool_calls:
                    self.messages.append(
                        {"role": "tool", "tool_call_id": call.id, "content": run_tool(call)}
                    )

            reply = "I hit the tool-call limit before finishing."
            self.messages.append({"role": "assistant", "content": reply})
            return reply
        except BaseException:
            del self.messages[checkpoint:]  # undo the partial turn
            raise


if __name__ == "__main__":
    bot = Agent()
    print(f"Assistant {MODEL}: Hello! How can I assist you today?")
    try:
        while True:
            question = input("You: ").strip()
            if question.lower() in ("exit", "quit"):
                break
            print(f"Assistant: {bot.chat(question)}")
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")