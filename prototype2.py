from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
from deepeval.models import OpenAIModel

judge_model = OpenAIModel(
    model="gpt-6-luna",
    temperature=1,
)

test_case = LLMTestCase(
    input="What is the capital of France?",
    actual_output="Paris is the capital of France.",
    retrieval_context=[
        "France is a country in Europe. Its capital city is Paris."
    ],
)

relevancy = AnswerRelevancyMetric(
    threshold=0.5,
    model=judge_model,
)

faithfulness = FaithfulnessMetric(
    threshold=0.5,
    model=judge_model,
)

evaluate(
    test_cases=[test_case],
    metrics=[relevancy, faithfulness],
)