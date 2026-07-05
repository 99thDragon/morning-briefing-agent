"""Milestone 1: verify the connection to OpenRouter before building anything else."""

import os

from dotenv import load_dotenv
from strands import Agent
from strands.models.litellm import LiteLLMModel

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key or api_key.startswith("sk-or-your"):
    raise SystemExit(
        "OPENROUTER_API_KEY is not set. Get a key at https://openrouter.ai "
        "and paste it into the .env file."
    )

model = LiteLLMModel(
    client_args={
        "api_key": api_key,
        "base_url": "https://openrouter.ai/api/v1",
    },
    model_id="openrouter/openrouter/free",
    params={"max_tokens": 256},
)

agent = Agent(model=model, tools=[])

result = agent("Say hello and tell me what model you are, in one sentence.")
print(result)
