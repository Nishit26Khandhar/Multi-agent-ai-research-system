"""
RAGAS Evaluation — Phase 6.2: LLM-judged answer quality metrics.

Role: measure things Phase 6.1's structural metrics genuinely CANNOT
— whether the final report is actually faithful to its evidence,
whether it's relevant to the question, and whether retrieval pulled
back the right context. These require semantic judgment (does this
sentence's meaning follow from that evidence?), which is exactly what
an LLM-as-judge is for — no rule-based check can do this reliably.

Why this is a separate file/concern from metrics.py: metrics.py
observes EXECUTION (did it run, how long, did it error) — that's
knowable for any run, success or failure. This file judges the
QUALITY of a successful run's output — it only makes sense to run
once you HAVE a final report to evaluate. Different inputs, different
judge (code vs. LLM), different cost profile (free vs. real API
calls) — hence kept separate rather than bolted onto MetricsCollector.

Metrics implemented (from your original roadmap):
  - Faithfulness: does the report's content actually follow from the
    provided evidence, or does it contain unsupported claims?
  - Answer Relevancy: does the report actually address the original
    question?
  - Context Precision: of the evidence retrieved, how much was
    actually relevant/used?
  - Context Recall: did the retrieved evidence cover what was needed
    to answer the question?
"""

import os
from dotenv import load_dotenv
from ragas import evaluate, EvaluationDataset
from ragas.metrics import Faithfulness, ResponseRelevancy, ContextPrecision, ContextRecall
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_openai import ChatOpenAI
from langchain_community.embeddings import HuggingFaceEmbeddings
from utils.logging_config import get_logger

load_dotenv()
logger = get_logger(__name__)


class RagasEvaluator:
    """
    Wraps the RAGAS library to score a completed research run against
    its own gathered evidence.

    Uses Groq's free-tier Llama 3.3 70B as the judge LLM (same model
    already used throughout the pipeline) and a local HuggingFace
    embedding model for the embeddings RAGAS needs — Groq has no
    embeddings endpoint, so this stays local/free instead of pulling
    in a second paid API.
    """

    def __init__(self, model: str = "openai/gpt-oss-120b"):
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found. Required for RAGAS's judge LLM.")

        judge_llm = ChatOpenAI(
            model=model,
            temperature=0.0,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )
        judge_embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

        self.llm = LangchainLLMWrapper(judge_llm)
        self.embeddings = LangchainEmbeddingsWrapper(judge_embeddings)

    def evaluate_run(
        self,
        question: str,
        answer: str,
        contexts: list[str],
        ground_truth: str = "",
    ) -> dict:
        """
        Score one completed run.

        Args:
            question: the original_query
            answer: the final_report text
            contexts: the raw evidence strings (search_results content
                      + rag_context content, combined) that were
                      available when generating the answer
            ground_truth: optional — only needed for Context Recall,
                          which measures whether retrieval covered
                          what was NEEDED. Without a ground truth
                          reference answer, Context Recall is skipped
                          and only Faithfulness/Relevancy/Precision
                          are computed (those only need
                          question+answer+contexts, not a reference).

        Returns a dict of metric_name -> score (0.0 to 1.0, higher is
        better for all four metrics).
        """
        metrics = [Faithfulness(), ResponseRelevancy(), ContextPrecision()]
        sample = {
            "user_input": question,
            "response": answer,
            "retrieved_contexts": contexts,
        }

        if ground_truth:
            metrics.append(ContextRecall())
            sample["reference"] = ground_truth

        dataset = EvaluationDataset.from_list([sample])

        logger.info(f"Running RAGAS evaluation for query: '{question[:60]}...'")
        result = evaluate(
            dataset=dataset,
            metrics=metrics,
            llm=self.llm,
            embeddings=self.embeddings,
        )

        scores = result.to_pandas().iloc[0].to_dict()
        # Strip out the raw input columns, keep only the computed
        # metric scores, for a clean return value.
        metric_scores = {
            k: round(float(v), 3)
            for k, v in scores.items()
            if k not in ("user_input", "response", "retrieved_contexts", "reference")
        }
        logger.info(f"RAGAS scores: {metric_scores}")
        return metric_scores


def build_contexts_from_state(search_results: list, rag_context: list) -> list[str]:
    """
    Helper: flatten a run's search_results + rag_context into the
    plain list[str] format RAGAS expects for `retrieved_contexts`.
    Kept as a standalone function (not a method) since it's pure data
    transformation, reusable wherever evaluation is triggered from
    (main.py, a future batch-eval script, etc.).
    """
    contexts = [r["content"] for r in search_results]
    contexts.extend(c["content"] for c in rag_context)
    return contexts


if __name__ == "__main__":
    # Quick manual smoke test — run with: python -m evaluation.ragas_eval
    # Requires GROQ_API_KEY (free) — RAGAS's metrics are computed by
    # making real LLM judge calls, not by any rule-based logic. Judge
    # embeddings run locally via HuggingFace, no key needed for those.
    # Unlike evaluation/citation_checker.py or evaluation/metrics.py,
    # which run entirely locally, this one still needs the judge LLM.
    evaluator = RagasEvaluator()

    fake_contexts = [
        "LangGraph is a library for building stateful, multi-actor "
        "applications with LLMs, extending LangChain with cyclic graph support."
    ]
    fake_answer = (
        "LangGraph is a library for building stateful multi-agent applications "
        "with LLMs. It extends LangChain by supporting cyclic graphs."
    )

    scores = evaluator.evaluate_run(
        question="What is LangGraph?",
        answer=fake_answer,
        contexts=fake_contexts,
    )
    print(scores)
