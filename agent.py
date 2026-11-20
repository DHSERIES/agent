import os
from openai import OpenAI
from dotenv import load_dotenv
import json
from tool_bags.tools_v5 import TOOLS_SCHEMA
from tool_bags.tool_call_middleware import tool_call_helper

# add the agent class for history impliment

# settings
load_dotenv()
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
client = OpenAI(api_key=OPENAI_API_KEY)
MODEL = "gpt-6-luna"
MAX_TOOL_ROUNDS = 30
MAX_MESSAGES = 50
MAX_HISTORY_TOKENS = None

try:
    with open("systems.md", "r", encoding="utf-8") as file:
        system_message = file.read()
except FileNotFoundError:
    system_message = "You are a helpful assistant."


def trim_history(messages, max_messages=50):
    system = messages[0]
    history = messages[1:]

    if len(history) <= max_messages:
        return messages

    tail = history[-max_messages:]

    start = next(
        (i for i, msg in enumerate(tail)
         if msg["role"] == "user"),
        None
    )

    if start is None:
        return [system]

    return [system] + tail[start:]

class agent():
    def __init__(self):        
        self.messages = [{"role": "system", "content": system_message}]

    def chat(self, user_message):
        self.messages.append(
            {"role": "user", "content": user_message}
            )
        self.messages = trim_history(self.messages, max_messages=MAX_MESSAGES)

        for _ in range(MAX_TOOL_ROUNDS):
            response = client.chat.completions.create(
                model=MODEL,
                messages=self.messages,
                tools=TOOLS_SCHEMA,
                tool_choice="auto",
                reasoning_effort="none"
            )

            message = response.choices[0].message

            # No tool calls: return answer
            if not message.tool_calls:
                self.messages.append({'role':'assistant', 'content': message.content or ""})
                return message.content or ""
            
            # ----- Execute tools -----
            self.messages.append(message.model_dump(exclude_none=True))
            
            for tool_call in message.tool_calls:
                try:
                    result = tool_call_helper(tool_call)
                    if (
                        not isinstance(result, dict)
                        or not isinstance(result.get("success"), bool)
                        or "data" not in result
                        or "error" not in result
                    ):
                        raise ValueError("Middleware returned an invalid result")

                    if result["success"]:
                        tool_data = result["data"]
                        if (
                            not isinstance(tool_data, dict)
                            or tool_data.get("tool_call_id") != tool_call.id
                            or tool_data.get("name") != tool_call.function.name
                            or tool_data.get("status") not in ("success", "error")
                            or "data" not in tool_data
                            or "error" not in tool_data
                        ):
                            raise ValueError("Middleware returned an invalid tool response")
                    elif not isinstance(result["error"], str):
                        raise ValueError(
                            "Middleware returned a failure without an error message"
                        )

                    content = json.dumps(result, default=str, allow_nan=False)
                except Exception as error:
                    result = {
                        "success": False,
                        "data": None,
                        "error": (
                            f"Could not report the tool outcome ({type(error).__name__}: {error}). "
                            "Check whether the tool performed the action before retrying."
                        ),
                    }
                    content = json.dumps(result)

                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": content,
                })

                if result["success"]:
                    tool_data = result["data"]
                    print(f"[Tool] {tool_data['name']} -> {tool_data['status']}")
                    if tool_data["status"] == "error":
                        print(f"[Tool Error] {tool_data['error']}")
                else:
                    print(f"[Middleware Error] {result['error']}")

        final_response = client.chat.completions.create(
            model=MODEL,
            messages=self.messages
        )
        self.messages.append({'role':'assistant','content':final_response.choices[0].message.content or ""})
    
        return final_response.choices[0].message.content or ""

if __name__ == "__main__":
    agent = agent()
    print(f"Assistant {MODEL}: Hello! How can I assist you today?")
    try:
        while True:
            question = input("You: ")
            if question.lower() in ["history", "show history"]:
                print("Conversation History:")
                for msg in agent.messages:
                    role = msg["role"]
                    content = msg.get("content", "[Tool call]")
                    print(f"{role.capitalize()}: {content}")
                continue
            if question.lower() in ["exit", "quit"]:
                break
            reply = agent.chat(question)
            print(f"Assistant: {reply}")
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
