"""LangGraph agent that drafts a "master note" — a Map of Content (MOC)
index — for a vault folder, in the same style the vault's own real MOC
notes already use (confirmed against a real example before writing this
prompt: frontmatter tags including `moc`, a short intro, headed sections
grouping `[[wikilinks]]` to the actual notes).

Per CLAUDE.md architecture principle #4, exploring the folder structure
uses the vault's own MCP server (VaultClient.mcp_session) as the agent's
tool. Each subject's real `Introduction.md` content (a real convention in
this vault — confirmed present under every real subject folder) is a
different matter: it's fetched deterministically via VaultClient's REST
methods *before* the agent runs at all, not through the agent's own tool
calls. That split isn't arbitrary — real models tested against this task
proved unreliable at reliably chaining a vault_list-then-vault_read-per-
subfolder sequence on their own (see `_run_once`'s docstring), so the one
part of this job that has a strict correctness requirement — "never invent
a subject's description" — is done in plain Python instead of trusted to
the model's tool-calling discipline.
"""

from __future__ import annotations

from langchain_core.messages import ToolMessage
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.prebuilt import create_react_agent

from app.ollama_client import get_chat_model
from app.vault_client import VaultClient

SYSTEM_PROMPT = (
    "You write a \"master note\" — a Map of Content (MOC) index — for a folder "
    "in the user's Obsidian vault, in the same style people write these by hand: "
    "a short intro sentence, then headed sections grouping [[wikilink]]s to the "
    "actual notes and subfolders inside.\n\n"
    "Use vault_list to explore. Start by listing the target folder, then list "
    "each of its direct subfolders to see what's inside — don't go deeper than "
    "two levels, and if a folder has many files, pick a representative handful "
    "rather than listing every one. Only link to files/folders you actually saw "
    "via vault_list — never invent a note name.\n\n"
    "The user message may also include real Introduction.md content for one or "
    "more subfolders, already read for you. If it's there, use ONLY what it "
    "actually says — verbatim, e.g. a course's full form or one-line "
    "description — as that subject's description in your index. This is real "
    "information the user already wrote; never invent, guess, or embellish a "
    "description. If a subfolder has no supplied Introduction.md content, just "
    "list it with no description rather than making one up.\n\n"
    "Stop exploring as soon as you have enough to write a useful index.\n\n"
    "Your FINAL reply — after you are done calling tools — must be the complete "
    "Markdown body of the note and nothing else: no frontmatter, no code fences, "
    "no commentary about what you're doing, and never empty. Start directly with "
    "a single `# Title` heading."
)


class MasterNoteGenerationError(RuntimeError):
    """Raised when the agent produced no usable content after retrying —
    surfaced as a real error rather than silently writing a near-empty or
    fabricated note to the vault (see the Phase 9 addendum in CLAUDE.md:
    these failure modes were caught in testing, not theoretical — an Ollama
    *cloud* model intermittently 500ing or returning an outright empty
    reply, a small local model emitting a fake tool-call JSON blob as its
    "final answer" instead of actually invoking the tool, and a model that
    skips tool calls entirely and just writes fluent, plausible-looking,
    completely invented Markdown with no connection to the real vault)."""


def _looks_unusable(content: str) -> bool:
    """Catches the failure modes visible in the final text alone: a
    genuinely empty reply, and a reply that's actually a hallucinated
    tool-call blob rather than prose (seen from a small local model that
    didn't reliably use real tool calling through this stack). The
    never-called-a-real-tool failure mode is NOT visible here — a model
    that skips tools produces perfectly normal-looking prose — so `_run_once`
    checks for that separately, in the message trace rather than the text."""
    if not content:
        return True
    stripped = content.strip().lstrip("`")
    return stripped.startswith(("json", "{")) and ('"vault_list"' in content or '"vault_read"' in content)


def _has_real_tool_call(messages: list) -> bool:
    """True only if a tool actually ran and returned a real result at some
    point in the conversation. Guards against a model that never calls
    vault_list at all and just answers directly with fluent, well-formatted,
    entirely fabricated content — indistinguishable from a genuine index by
    looking at the text alone (confirmed directly: qwen2.5-coder:7b did
    exactly this, inventing folders like "Getting Started" and
    "Troubleshooting" that do not exist anywhere in the real vault)."""
    return any(isinstance(m, ToolMessage) for m in messages)


def _format_introductions(introductions: dict[str, str]) -> str:
    if not introductions:
        return ""
    blocks = [f"### {name}\n{content}" for name, content in introductions.items()]
    return (
        "\n\nReal Introduction.md content, already read for you — use this "
        "verbatim for these subjects' descriptions, do not invent anything "
        "beyond what's written here:\n\n" + "\n\n".join(blocks)
    )


async def _run_once(
    client: VaultClient, folder_path: str, model_name: str | None, introductions: dict[str, str]
) -> str:
    """A single attempt. `introductions` (from `gather_subject_introductions`,
    fetched once by the caller — see module docstring for why this isn't
    left to the agent's own tool calls) is injected directly into the user
    message rather than requiring the model to fetch it itself: testing
    showed models reliably call vault_list to enumerate subfolders but then
    stop with an empty reply partway through the much longer chain of
    per-subfolder vault_read calls this would otherwise require."""
    async with client.mcp_session() as session:
        tools = await load_mcp_tools(session)
        agent_tools = [t for t in tools if t.name == "vault_list"]

        model = get_chat_model(model=model_name, temperature=0.4)
        agent = create_react_agent(model, agent_tools, prompt=SYSTEM_PROMPT)

        target = folder_path or "the vault root"
        user_content = (
            f"Write a master note / MOC for this vault folder: {target!r} "
            f"(vault_list path argument: {folder_path!r})." + _format_introductions(introductions)
        )
        result = await agent.ainvoke({"messages": [{"role": "user", "content": user_content}]})
        messages = result["messages"]
        if not _has_real_tool_call(messages):
            # Treated the same as an empty reply by the caller: the model
            # never actually looked at the vault, so whatever it wrote is
            # not trustworthy regardless of how polished it reads.
            return ""
        return str(messages[-1].content).strip()


async def generate_master_note(client: VaultClient, folder_path: str, model_name: str | None = None) -> str:
    """Returns the generated note's Markdown body (frontmatter is added by
    the caller, matching every other vault-write path in this codebase).

    Retries once with a fresh conversation on either observed failure mode
    (see `_looks_unusable`) or an outright exception from the model call
    (e.g. an Ollama cloud model's transient 500) before giving up — a single
    retry cleared both in testing; raises rather than writing a broken note
    if it fails twice in a row. Introduction.md content is gathered once,
    up front, and reused across both attempts rather than re-fetched per
    retry — it's plain REST reads, not model output, so there's nothing
    about a retry that would change it."""
    introductions = await client.gather_subject_introductions(folder_path)

    last_error: Exception | None = None
    for _attempt in range(2):
        try:
            content = await _run_once(client, folder_path, model_name, introductions)
        except Exception as exc:  # noqa: BLE001 — genuinely any model/tool failure is retry-worthy here
            last_error = exc
            continue
        if not _looks_unusable(content):
            return content

    detail = f" ({last_error})" if last_error else ""
    raise MasterNoteGenerationError(
        f"The AI didn't return usable content twice in a row{detail} — try again, or try a different model "
        "in Settings (a local, non-cloud model may be more reliable here)."
    )
