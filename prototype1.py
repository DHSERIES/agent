import asyncio

import requests
from deepeval import evaluate
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase, SingleTurnParams
from deepeval.metrics import GEval


class CustomLLM(DeepEvalBaseLLM):
    def __init__(self):
        self.endpoint = "https://announces-motorola-launched-ciao.trycloudflare.com/api/generate"
        self.model_name = "qwen3.5:9b"
        super().__init__(model=self.model_name)

    def load_model(self):
        return self

    def generate(self, prompt, schema=None, **kwargs):
        if schema is not None:
            prompt = (
                f"{prompt}\n\nReturn only valid JSON matching this schema:\n{schema}"
            )

        response = requests.post(
            self.endpoint,
            json={
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
            },
            timeout=120,
        )
        response.raise_for_status()
        return response.json()["response"]

    async def a_generate(self, prompt, schema=None, **kwargs):
        return await asyncio.to_thread(self.generate, prompt, schema, **kwargs)

    def get_model_name(self):
        return self.model_name


custom_llm = CustomLLM()

test_case = LLMTestCase(
    input="What is the capital of France?",
    actual_output="Paris is the capital of France.",
    expected_output="Paris",
)

correctness = GEval(
    name="Correctness",
    criteria="Check whether the actual output correctly answers the input.",
    evaluation_params=[
        SingleTurnParams.INPUT,
        SingleTurnParams.ACTUAL_OUTPUT,
        SingleTurnParams.EXPECTED_OUTPUT,
    ],
    model=custom_llm,
)

evaluate(
    test_cases=[test_case],
    metrics=[correctness],
)