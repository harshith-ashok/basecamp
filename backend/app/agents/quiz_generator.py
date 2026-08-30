"""LangGraph node that fills in explanations — and, where quiz_parser.py's
structural heuristic found no marked answer, the answer itself — for a
batch of parsed quiz questions. A real explanation genuinely requires
understanding the material, so unlike the mockup's placeholder text this
step always runs, for every question.
"""

from __future__ import annotations

import json
import re
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.ollama_client import get_chat_model

SYSTEM_PROMPT = (
    "You are given a JSON array of quiz questions, each with its options and "
    "(if known) its marked-correct answer. For every question, write a "
    "one-to-two sentence explanation of why the answer is correct. For any "
    "question whose \"answer\" is null, first decide the best answer from its "
    "options (or your own knowledge if it has none). "
    "Reply with ONLY a JSON array, one object per question in the same order, "
    'each shaped exactly like: {"n": <position>, "answer": "<answer text>", '
    '"explanation": "<text>"}. No other text before or after the JSON.'
)


class _State(TypedDict):
    questions: list[dict]
    result: list[dict]
    model_name: str | None


async def _generate(state: _State) -> _State:
    model = get_chat_model(model=state.get("model_name"), temperature=0.3)
    payload = [
        {"n": q["position"], "question": q["question"], "options": q["options"], "answer": q["answer"]}
        for q in state["questions"]
    ]
    response = await model.ainvoke(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(payload)},
        ]
    )
    text = str(response.content)
    match = re.search(r"\[.*\]", text, re.DOTALL)
    try:
        parsed = json.loads(match.group(0)) if match else []
    except json.JSONDecodeError:
        parsed = []
    return {"questions": state["questions"], "result": parsed, "model_name": state.get("model_name")}


_graph = StateGraph(_State)
_graph.add_node("generate", _generate)
_graph.set_entry_point("generate")
_graph.add_edge("generate", END)
_compiled = _graph.compile()


async def fill_answers_and_explanations(questions: list[dict], model_name: str | None = None) -> list[dict]:
    """Merges AI-generated explanations (and inferred answers, where the
    heuristic found none) back into the draft questions. Falls back to a
    placeholder per-question if the model's reply couldn't be parsed, rather
    than failing the whole quiz."""
    if not questions:
        return []

    state = await _compiled.ainvoke({"questions": questions, "result": [], "model_name": model_name})
    by_position = {item.get("n"): item for item in state["result"] if isinstance(item, dict)}

    merged = []
    for q in questions:
        ai = by_position.get(q["position"], {})
        answer = q["answer"] or ai.get("answer") or (q["options"][0] if q["options"] else "—")
        explanation = ai.get("explanation") or "No explanation generated."
        merged.append(
            {
                "position": q["position"],
                "question": q["question"],
                "answer": answer,
                "explanation": explanation,
            }
        )
    return merged
