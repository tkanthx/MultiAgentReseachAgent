#!/usr/bin/env python3
"""
Evaluate the multi-agent LangGraph workflow against golden eval datasets using LangSmith integration.
This script creates a LangSmith dataset from the golden data, runs evaluations using LangSmith's
run_on_dataset, and logs results, traces, and metrics to a LangSmith project.

After evaluation, results, traces, and per-example QA/criteria/routing metrics are viewable in LangSmith.

Prerequisites:
- Set LANGCHAIN_API_KEY environment variable (obtain from https://smith.langchain.com)
- Set OPENAI_API_KEY for evaluators (as original code uses OpenAI-based evaluators)
- Enable tracing: LANGCHAIN_TRACING_V2="true" and LANGCHAIN_PROJECT="your_project_name"

Evaluation metrics (integrated via LangSmith):
- QA Correctness
- Criteria-based scoring (conciseness, relevance, faithfulness, completeness, correctness, coherence, specificity, actionability, accuracy_sql, accuracy_vector)
- Agent Routing Accuracy

No local CSV or charts; results are viewable in LangSmith UI.
"""

import os  # For environment variable manipulation
import json  # For parsing JSONL data
from pathlib import Path  # For handling file paths in a platform-independent way
from typing import Any, Dict, List  # Type hints for better code readability and IDE support
from datetime import datetime  # For generating unique timestamps in project names

from langchain_core.messages import HumanMessage  # For wrapping user queries into message format expected by LangGraph

# Enable LangSmith tracing globally for this script
# This allows all LangChain/LangGraph operations to be traced in LangSmith
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = "multiagent_evaluation"  # Customize this project name for organized traces

# Import LangSmith client and schemas for dataset management and evaluation
from langsmith import Client
from langsmith.schemas import Example, Run, DataType  # Example for dataset entries, Run for evaluation runs, DataType for specifying KV data

# Import LangSmith evaluation utilities
from langchain.smith.evaluation.runner_utils import run_on_dataset  # Core function to run evaluations on a dataset
from langchain.smith.evaluation.config import RunEvalConfig  # Configuration for evaluators in run_on_dataset
from langchain.smith.evaluation.string_run_evaluator import StringRunEvaluatorChain  # Wrapper for string-based evaluators with key mapping

# Import OpenAI integration for LLM-based evaluators
from langchain_openai import ChatOpenAI

# Import evaluator loading utility and schema
from langchain.evaluation import load_evaluator
from langchain.evaluation.schema import EvaluatorType  # Enum for specifying evaluator types like QA or CRITERIA

# Import the custom graph builder (assumed to be defined in graph.py)
from graph import build_graph

# -------------------------------------------------------------------
# 1) Build the workflow once at startup
# -------------------------------------------------------------------
# Compile the LangGraph workflow once to avoid recreation during evaluations
# This is efficient as the graph is reused for multiple test cases
compiled_workflow = build_graph()


def run_app(question: str) -> dict:
    """
    Execute a single query through the multi-agent LangGraph workflow.

    Args:
        question (str): The user query string to evaluate.

    Returns:
        dict: Contains final answer, retrieved_doc_ids (optional debugging), chosen agent, and messages.
    """
    state_in = {
        "messages": [HumanMessage(content=question)],
        "user_query": question,
        "enabled_agents": [
            "web_researcher",
            "data_researcher",
            "chart_generator",
            "chart_summarizer",
            "synthesizer",
        ],
    }
    result = compiled_workflow.invoke(state_in)
    return {
        "answer": result.get("final_answer", "") or "",
        "retrieved_doc_ids": result.get("retrieved_doc_ids", []) or [],
        "chosen_agent": (result.get("plan", {}) or {}).get("1", {}).get("agent"),
        "messages": result.get("messages", []) or [],
    }


# -------------------------------------------------------------------
# 2) Load golden dataset
# -------------------------------------------------------------------
def load_jsonl(path: Path) -> List[dict]:
    """
    Load a JSONL (JSON Lines) file into a list of dictionaries.

    Args:
        path (Path): Path to the JSONL file.

    Returns:
        List[dict]: List of parsed example dictionaries.
    """
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line.strip()) for line in f]


CANDIDATE_PATHS = [
    Path("./evals/all_eval.jsonl"),
    Path("golden_data/all_eval.jsonl"),
    Path("/mnt/data/evals/all_eval.jsonl"),
]
eval_path = next((p for p in CANDIDATE_PATHS if p.exists()), None)
if not eval_path:
    raise FileNotFoundError("Could not find all_eval.jsonl in expected locations.")

# If you prefer a specific file during testing, override here:
eval_data = load_jsonl(Path("/graph3/evals/golden_data/small_eval.jsonl"))

# Optional quick sanity test of the app
print(run_app("Identify our pending deals, research if they may be experiencing regulatory changes, and using the meeting notes for each customer, provide a new value proposition for each given the regulatory changes."))

# -------------------------------------------------------------------
# 3) Initialize LangSmith Client and Dataset
# -------------------------------------------------------------------
client = Client()
dataset_name = "multiagent_golden_dataset"

try:
    dataset = client.read_dataset(dataset_name=dataset_name)
    print(f"Using existing dataset: {dataset_name}")
except Exception:
    dataset = client.create_dataset(
        dataset_name=dataset_name,
        description="Golden dataset for multi-agent LangGraph evaluation"
    )
    print(f"Created new dataset: {dataset_name}")

# Clear existing examples (optional, but keeps re-runs clean)
examples = list(client.list_examples(dataset_id=dataset.id))
example_ids = [ex.id for ex in examples]
if example_ids:
    client.delete_examples(example_ids)

# Populate dataset
for ex in eval_data:
    client.create_example(
        inputs={
            "input": ex["input"],
            "gold_relevant_docs": ex.get("gold_relevant_docs", []),  # kept as metadata; not scored now
            "agent_hint": ex.get("agent_hint"),
        },
        outputs={
            "output": ex.get("reference", "") or "",
        },
        dataset_id=dataset.id,
        metadata={
            "id": ex.get("id"),
            **{k: v for k, v in ex.items() if k not in ["input", "reference", "agent_hint", "gold_relevant_docs", "id"]}
        }
    )

print(f"Populated dataset with {len(eval_data)} examples.")


# -------------------------------------------------------------------
# 4) Define Prediction Function (Chain)
# -------------------------------------------------------------------
def predict(inputs: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangSmith-compatible prediction function that runs one example through the graph.

    Args:
        inputs (Dict[str, Any]): Example inputs, e.g., {"input": "query", ...}.

    Returns:
        Dict[str, Any]: Outputs for evaluators (answer, chosen agent, optional debug fields).
    """
    question = inputs["input"]
    out = run_app(question)
    return {
        "output": out["answer"],
        "retrieved_doc_ids": out["retrieved_doc_ids"],  # not scored; useful for debugging
        "chosen_agent": out["chosen_agent"],
    }


# -------------------------------------------------------------------
# 5) Define Evaluators (QA + Criteria + Routing only)
# -------------------------------------------------------------------
eval_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# QA evaluator compares prediction to reference
qa_eval_chain = load_evaluator(EvaluatorType.QA, llm=eval_llm)
qa_evaluator = StringRunEvaluatorChain.from_run_and_data_type(
    evaluator=qa_eval_chain,
    run_type="chain",
    data_type=DataType.kv,
    input_key="input",
    prediction_key="output",
    reference_key="output",
)

# Criteria evaluators (qualitative rubrics)
criteria = {
    "conciseness": """
                        Meaning:
                        Evaluate whether the answer communicates the necessary information without verbosity, filler, or repetition.
                        
                        Use when:
                        - Users want a direct response (executive summaries, short answers, chat UX with tight token budgets).
                        - You already have strict length or token constraints for the final answer.
                        
                        What “good” looks like:
                        - Clear, minimal wording; no rambling.
                        - Avoids redundant restatements and unnecessary background.
                        - Uses short sentences and bullets when helpful.
                        
                        What “poor” looks like:
                        - Long preambles, repeated points, filler phrases (“As an AI…”, “It is important to note…”).
                        - Explaining obvious context the user didn’t ask for.
                        
                        Examples:
                        - Good (concise): “Top 3 risks: regulatory delay, vendor lock-in, and data quality. Mitigations: phased pilots, multi-cloud RFP, and DQ SLAs.”
                        - Poor (verbose): “It is important to note that there are many different kinds of risks that one must consider in the software development lifecycle… (several paragraphs)”
                        
                        Scoring guidance (1–5):
                        1 = very verbose, lots of filler; 3 = acceptable brevity; 5 = crisp and to the point.
                    """,
    "relevance":    """
                        Meaning:
                        Assess whether the answer directly addresses the user’s question and stays on topic.
                        
                        Use when:
                        - You want to penalize drift (answers that wander into unrelated areas).
                        - You’re measuring routing quality or prompt adherence.
                        
                        What “good” looks like:
                        - Focused on the asked question.
                        - All major parts of the question are addressed; no off-topic content.
                        
                        What “poor” looks like:
                        - Adds irrelevant details not requested.
                        - Ignores the main question or answers a different question.
                        
                        Examples:
                        - Question: “List pending deals and propose next steps.”
                          Good: “Pending: ACME ($200k), Globex ($120k). Next steps: schedule compliance review, refresh value prop with SLA metrics.”
                          Poor: “A deal is a commercial arrangement between two parties… (definition)”
                        
                        Scoring guidance (1–5):
                        1 = off-topic; 3 = partially relevant; 5 = fully on-topic with direct coverage.
                    """,
    "faithfulness": """
                        Meaning:
                        Judge whether the answer is grounded in the provided references/context (or data) and avoids unsupported claims.
                        
                        Use when:
                        - RAG systems must cite or stay within retrieved evidence.
                        - Hallucinations must be minimized (medical/legal/financial/analytics).
                        
                        What “good” looks like:
                        - Claims are traceable to the given context or clearly marked as assumptions.
                        - No invented facts, numbers, or names.
                        
                        What “poor” looks like:
                        - States facts not supported by sources.
                        - Misquotes or misinterprets evidence; fabricates citations.
                        
                        Examples:
                        - With meeting notes stating “renewal risk due to SLA breaches”:
                          Good: “Renewal is at risk due to repeated SLA breaches noted in the 2025-09-18 meeting.”
                          Poor: “Renewal closed lost last week due to pricing” (not in context).
                        
                        Scoring guidance (1–5):
                        1 = hallucinated/unsupported; 3 = mostly grounded with minor leaps; 5 = fully supported by context.
                    """,
    "completeness": """
                        Meaning:
                        Measure whether the answer covers all required parts of the user’s question.
                        
                        Use when:
                        - Multi-part prompts (e.g., “summarize, then compare, then recommend”).
                        - Grading structured tasks or checklists.
                        
                        What “good” looks like:
                        - Addresses every sub-question or requirement.
                        - Includes all requested elements (e.g., pros/cons, next steps, costs).
                        
                        What “poor” looks like:
                        - Omits key sections or only answers the first part.
                        - Gives a partial list where a full set was requested.
                        
                        Examples:
                        - Prompt: “Identify pending deals, research regulatory changes, propose per-deal value prop.”
                          Good: Lists pending deals, summarizes relevant regulations, gives tailored value props for each.
                          Poor: Only lists pending deals; no research or value props.
                        
                        Scoring guidance (1–5):
                        1 = largely incomplete; 3 = covers most but misses some parts; 5 = fully complete.
                    """,
    "correctness":  """
                        Meaning:
                        Evaluate factual correctness against the reference/ground truth (numbers, names, dates, logic).
                        
                        Use when:
                        - There is a reliable reference answer or data (SQL results, official docs).
                        - Accuracy is critical (KPIs, compliance, financials).
                        
                        What “good” looks like:
                        - Accurate facts and calculations.
                        - Uses the correct entities and timelines.
                        
                        What “poor” looks like:
                        - Wrong quantities, misattributed names, incorrect dates.
                        - Logical mistakes leading to wrong conclusions.
                        
                        Examples:
                        - Reference: “Closed revenue = 1.2M.” 
                          Good: “Closed revenue is 1.2M, up 12% QoQ.”
                          Poor: “Closed revenue is ~900k” or “2.4M” (incorrect).
                        
                        Scoring guidance (1–5):
                        1 = multiple material errors; 3 = minor inaccuracies; 5 = fully correct.
                    """,
    "coherence":    """
                        Meaning:
                        Assess the logical flow, structure, and readability of the answer.
                        
                        Use when:
                        - Answers are multi-paragraph or involve reasoning/steps.
                        - You care about narrative clarity and organization.
                        
                        What “good” looks like:
                        - Clear structure (headings, bullets, or stepwise logic).
                        - Sentences connect logically; transitions make sense.
                        
                        What “poor” looks like:
                        - Jumps between ideas without transitions.
                        - Contradictions or inconsistent terminology.
                        
                        Examples:
                        - Good: “Context → Findings → Implications → Recommendations” with smooth transitions.
                        - Poor: Mixed points in random order; contradictions across paragraphs.
                        
                        Scoring guidance (1–5):
                        1 = confusing, disorganized; 3 = readable but rough; 5 = well-structured and smooth.
                     """,
    "specificity":   """
                        Meaning:
                        Judge whether the answer includes precise, concrete details rather than vague generalities.
                        
                        Use when:
                        - You want actionable outputs (numbers, names, timelines).
                        - Evaluating depth/utility vs hand-wavy responses.
                        
                        What “good” looks like:
                        - Uses exact figures, dates, entities, and constraints.
                        - Provides examples or references where relevant.
                        
                        What “poor” looks like:
                        - Generic statements, clichés, or vague “best practices” without detail.
                        
                        Examples:
                        - Good: “Target a 10% cost reduction by consolidating from 3 vendors to 1 within Q4; renegotiate Tier-2 support.”
                        - Poor: “Try to reduce costs and improve processes over time.”
                        
                        Scoring guidance (1–5):
                        1 = very generic; 3 = some specifics; 5 = rich, precise details.
                     """,
    "actionability": """
                        Meaning:
                        Evaluate whether recommendations translate into concrete next steps that a user can execute.
                        
                        Use when:
                        - The task requires plans, playbooks, or next actions.
                        - PM/sales/ops workflows where guidance drives execution.
                        
                        What “good” looks like:
                        - Clear tasks, owners, timeline, and acceptance criteria where applicable.
                        - Sequenced steps with dependencies and risks.
                        
                        What “poor” looks like:
                        - Abstract advice without who/what/when/how.
                        - Suggestions that cannot be acted on.
                        
                        Examples:
                        - Good: “By Friday: Legal drafts addendum; Sales schedules CISO call; CS prepares 2-page SLA scorecard.”
                        - Poor: “Improve stakeholder alignment and communicate value better.”
                        
                        Scoring guidance (1–5):
                        1 = not actionable; 3 = partially actionable; 5 = highly executable.
                    """,
    "accuracy_sql": """
                        Meaning:
                        Check that the answer reflects SQL query results correctly (values, filters, joins, aggregations).
                        
                        Use when:
                        - The answer summarizes or explains outputs of SQL/warehouse queries.
                        - You need to enforce data-backed responses.
                        
                        What “good” looks like:
                        - Numbers and categories match query outputs.
                        - Descriptions of filters/constraints are correct (e.g., date range, status).
                        
                        What “poor” looks like:
                        - Misreads the result table, wrong totals or groupings.
                        - Claims not supported by the query.
                        
                        Examples:
                        - Query result says 12 pending deals totaling 1.2M.
                          Good: “12 pending deals, total 1.2M; median deal size 85k; top sector: healthcare.”
                          Poor: “About ten deals pending; total near 900k.”
                        
                        Scoring guidance (1–5):
                        1 = materially inconsistent; 3 = minor mismatches; 5 = fully aligned with SQL outputs.
                       """,
    "accuracy_vector": """
                            Meaning:
                            Verify that the answer faithfully reflects unstructured source content (notes, PDFs, docs)
                            retrieved via vector search or RAG. This focuses on accurate paraphrase/synthesis of those sources.
                            
                            Use when:
                            - Answers quote or summarize unstructured documents.
                            - Preventing misrepresentation of notes, contracts, or research is critical.
                            
                            What “good” looks like:
                            - Key claims correctly paraphrase the retrieved passages.
                            - Citations or doc references map to the right assertions.
                            
                            What “poor" looks like:
                            - Misquotes, reverses the meaning, or attributes statements to the wrong document.
                            - Draws conclusions not supported by the retrieved text.
                            
                            Examples:
                            - Meeting notes say: “Risk: compliance audit in Q4; customer wants stronger SLA metrics.”
                              Good: “Customer flagged a Q4 compliance audit and asked for stronger SLA metrics.”
                              Poor: “Customer completed a Q4 audit and no SLA changes needed.”
                            
                            Scoring guidance (1–5):
                            1 = significant misrepresentation; 3 = mostly accurate with minor slips; 5 = faithful and precise.
                      """,
}

criteria_evaluators = []
for criterion, description in criteria.items():
    crit_eval_chain = load_evaluator(
        EvaluatorType.CRITERIA,
        llm=eval_llm,
        criteria={criterion: description},
    )
    crit_evaluator = StringRunEvaluatorChain.from_run_and_data_type(
        evaluator=crit_eval_chain,
        run_type="chain",
        data_type=DataType.kv,
        input_key="input",
        prediction_key="output",
        reference_key="output",
    )
    criteria_evaluators.append(crit_evaluator)


# -------------------------------------------------------------------
# 6) Custom Evaluator: Routing Accuracy ONLY (removed P/R)
# -------------------------------------------------------------------
def routing_accuracy(run: Run, example: Example) -> List[Dict[str, Any]]:
    """
    Compute per-example agent routing accuracy (binary).

    Args:
        run (Run): Executed run object with outputs.
        example (Example): The dataset example with inputs.

    Returns:
        List[Dict[str, Any]]: A single metric dict with key 'routing_accuracy'.
    """
    metrics: List[Dict[str, Any]] = []

    chosen = (run.outputs or {}).get("chosen_agent")
    gold_agent = (example.inputs or {}).get("agent_hint")
    if chosen is not None and gold_agent is not None:
        metrics.append({
            "key": "routing_accuracy",
            "score": 1.0 if chosen == gold_agent else 0.0
        })
    return metrics


# -------------------------------------------------------------------
# 7) Run Evaluations with LangSmith
# -------------------------------------------------------------------
evaluation_config = RunEvalConfig(
    evaluators=[
        qa_evaluator,
        *criteria_evaluators,
        routing_accuracy,  # custom routing metric only
    ],
    experiment_prefix="multiagent-run-",
)

unique_project_name = f"multiagent_evaluation_project_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

print("Starting evaluation run_on_dataset...")
results = run_on_dataset(
    client=client,
    dataset_name=dataset_name,
    llm_or_chain_factory=predict,
    evaluation=evaluation_config,
    concurrency_level=5,
    project_name=unique_project_name,
)
print(f"Evaluation complete! Results logged to LangSmith project: {results}")

print("View traces, metrics, and datasets at https://smith.langchain.com")