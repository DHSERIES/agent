import os
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import json

load_dotenv()
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
client = OpenAI(api_key=OPENAI_API_KEY)
MODEL = "gpt-4o-mini"

WORKSPACE = Path(__file__).parent / "workspace"
# ----- the tools , in plain python ------

def list_files() -> str:
    """List the files in the assistant workspace directory."""
    files = [p.name for p in WORKSPACE.iterdir() if p.is_file()]
    return "\n".join(files) if files else "Empty"

def read_file(filename: str) -> str:
    """Read a file from the assistant workspace directory."""
    file_path = WORKSPACE / filename
    if not file_path.exists():
        return f"File '{filename}' does not exist."
    with open(file_path, "r") as f:
        return f.read()

TOOLS = {"list_files": list_files, "read_file": read_file,}

# ----- what model see : a json description of each tool -----
TOOLS_SCHEMA = [
    {
    "type": "function",
    "function": {
        "name": "list_files",
        "description": "List the files in the assistant workspace directory.",
        "parameters": {"type": "object", "properties": {}},
            },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file from the assistant workspace directory.",
            "parameters": {
                "type": "object",
                "properties": {"filename": {"type": "string"}},      
                "required": ["filename"]    
            },
        },
    },
]

def chat(user_message):
    messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_message}
        ]
    
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS_SCHEMA,
    )
    message = response.choices[0].message

    if not message.tool_calls:
        return message.content or ""

    messages.append(message)
    for call in message.tool_calls:
        args = json.loads(call.function.arguments or "{}")
        print(f"Tool call: {call.function.name} with arguments {args}")
        result = TOOLS[call.function.name](**args)
        messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    final_response = client.chat.completions.create(model=MODEL, messages=messages)
    return final_response.choices[0].message.content or ""

if __name__ == "__main__":
    print(f"Assistant {MODEL}: Hello! How can I assist you today?")
    try:
        while True:
            question = input("You: ")
            if question.lower() in ["exit", "quit"]:
                break
            reply = chat(question)
            print(f"Assistant: {reply}")
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
