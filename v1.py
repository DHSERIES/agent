from langchain.agents import create_agent
from dotenv import load_dotenv
import os
from openai import OpenAI
load_dotenv()  # Load environment variables from .env file


api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

agent = create_agent(
    model="openai:gpt-4.1-mini",
    tools=[],
    system_prompt="You are a helpful AI assistant."
)

result = agent.invoke({
    "messages": [
        {
            "role": "user",
            "content": "Explain what Python is."
        }
    ]
})

print(result["messages"][-1].content)
