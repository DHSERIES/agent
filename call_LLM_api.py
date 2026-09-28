from openai import OpenAI
import os
from dotenv import load_dotenv


load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key)


# response_completion = client.chat.completions.create(
#   model="gpt-6-luna",
#   messages=[],
#   response_format={
#     "type": "text"
#   },
#   verbosity="medium",
#   reasoning_effort="medium",
#   store=False
# )

# response = client.responses.create(
#     model="gpt-5.6-luna",
#     input="Explain quantum computing simply.",
# )
response = client.responses.create(
    # Required
    model="gpt-6-luna",
    input="Explain quantum computing simply.",

    # # Instructions
    # instructions=None,

    # # Conversation
    # previous_response_id=None,
    # conversation=None,

    # # Reasoning
    # reasoning=None,

    # # Text / output
    # text=None,

    # # Sampling
    # temperature=None,
    # top_p=None,

    # # Output length
    # max_output_tokens=None,

    # # Tools
    # tools=None,
    # tool_choice=None,
    # parallel_tool_calls=True,

    # # Storage
    # store=True,

    # # Streaming
    # stream=False,
    # stream_options=None,

    # # Background execution
    # background=False,

    # # Service
    # service_tier="auto",

    # # Metadata
    # metadata=None,

    # # Prompt caching
    # prompt_cache_key=None,
    # prompt_cache_retention=None,

    # # Extra output information
    # include=None,

    # # Context management
    # context_management=None,

    # # Safety
    # safety_identifier=None,

    # # Truncation
    # truncation="disabled",
)

print(response.output_text)