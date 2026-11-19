import os
from openai import OpenAI
from dotenv import load_dotenv
import json
from documents.tools_v2 import TOOLS_SCHEMA, TOOLS

# change to luna6 model

# settings
load_dotenv()
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
client = OpenAI(api_key=OPENAI_API_KEY)
MODEL = "gpt-6-luna"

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
    tool_called = 0

    while tool_called < 10:
    
        tool_called += 1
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
        
        if message.tool_calls:
            # Save assistant tool calls
            messages.append(message.model_dump(exclude_none=True))

            for tool_call in message.tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)

                result = TOOLS[function_name](**arguments)

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result)
                })
                print(f"Tool call {function_name} completed. Continuing to {tool_called} iteration...")    
    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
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
