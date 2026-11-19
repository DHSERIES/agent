import os
from openai import OpenAI
from dotenv import load_dotenv
import json
from documents.tools_v3 import TOOLS_SCHEMA
from tool_call_middleware import tool_call_helper

# add tools error handling

# settings
load_dotenv()
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
client = OpenAI(api_key=OPENAI_API_KEY)
MODEL = "gpt-6-luna"
MAX_TOOL_ROUNDS = 10

try:
    with open("systems.md", "r", encoding="utf-8") as file:
        system_message = file.read()
except FileNotFoundError:
    system_message = "You are a helpful assistant."

def chat(user_message):
    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message}
    ]
    
    for _ in range(MAX_TOOL_ROUNDS):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
            reasoning_effort="none"
        )

        message = response.choices[0].message

        # No tool calls: return answer
        if not message.tool_calls:
            return message.content or ""
        
        # ----- Execute tools -----
        messages.append(message.model_dump(exclude_none=True))
        
        for tool_call in message.tool_calls:
            result = tool_call_helper(tool_call)
            # Return tool result to the model
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(
                    result,
                    ensure_ascii=False,
                    default=str
                )
            })
            # ----- Logging -----
            if result["success"]:
                tool_data = result["data"]
                print(
                    f"[Tool] {tool_data['name']} "
                    f"-> {tool_data['status']}"
                    )
                
                if tool_data["status"] == "error":
                    print(f"[Tool Error] {tool_data['error']}")
            else:
                print(f"[Middleware Error] {result['error']}")
            
    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tool_choice="none",
    )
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
