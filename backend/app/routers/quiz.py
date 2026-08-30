import re
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.agents.dump_categorizer import suggest_subject
from app.agents.quiz_generator import fill_answers_and_explanations
from app.db import get_session
from app.models import Quiz, QuizQuestion
from app.models import Settings as SettingsRow
from app.quiz_parser import parse_quiz_heuristic
from app.vault_client import VaultClient, VaultUnreachableError

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


def get_vault_client(request: Request) -> VaultClient:
    return request.app.state.vault_client


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


@router.get("")
async def list_quizzes(session: AsyncSession = Depends(get_session)):
    return (await session.exec(select(Quiz).order_by(Quiz.created_at.desc()))).all()


@router.post("/analyze")
async def analyze_quiz(body: dict, request: Request, session: AsyncSession = Depends(get_session)):
    text = (body.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="text is required")

    draft = parse_quiz_heuristic(text)
    if not draft:
        raise HTTPException(
            status_code=422,
            detail=(
                "Could not detect questions — paste a whole Google Form as-is (lettered options are "
                "detected automatically), or separate each question and its options with a blank line."
            ),
        )

    settings_row = (await session.exec(select(SettingsRow))).first()
    model_name = settings_row.ollama_model if settings_row else None
    scope_path = settings_row.vault_folder_path if settings_row else ""

    client = get_vault_client(request)
    try:
        subject = await suggest_subject(client, text, model_name=model_name, scope_path=scope_path)
    except Exception:
        subject = "unsorted"

    questions = await fill_answers_and_explanations(draft, model_name=model_name)

    suggested_name = f"{_slugify(subject)}-quiz-{date.today().isoformat()}"
    return {"suggested_name": suggested_name, "suggested_subject": subject, "questions": questions}


@router.post("/save")
async def save_quiz(body: dict, request: Request, session: AsyncSession = Depends(get_session)):
    name = (body.get("name") or "").strip()
    subject = (body.get("subject") or "").strip()
    questions = body.get("questions") or []
    if not name or not subject or not questions:
        raise HTTPException(status_code=400, detail="name, subject, and questions are required")

    client = get_vault_client(request)
    vault_path = f"{subject}/{name}.md"

    lines = [f"---\ntags: [{subject}]\n---\n", f"# {name}\n"]
    for i, q in enumerate(questions, start=1):
        lines.append(f"## Q{i}: {q['question']}")
        lines.append(f"**Answer:** {q['answer']}\n")
        lines.append("<details>\n<summary>Explanation</summary>\n")
        lines.append(f"{q['explanation']}\n")
        lines.append("</details>\n")
    note_content = "\n".join(lines)

    try:
        await client.write_note(vault_path, note_content)
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    quiz = Quiz(name=name, subject=subject, vault_path=vault_path, synced=True)
    session.add(quiz)
    await session.commit()
    await session.refresh(quiz)

    rows = [
        QuizQuestion(
            quiz_id=quiz.id,
            question=q["question"],
            answer=q["answer"],
            explanation=q.get("explanation"),
            position=i,
        )
        for i, q in enumerate(questions)
    ]
    session.add_all(rows)
    await session.commit()
    await session.refresh(quiz)

    return quiz
