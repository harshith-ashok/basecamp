"""LangGraph agent that proposes a subject folder for a Dump-space item.

Per CLAUDE.md's architecture principle #4, the agent's toolset is the
vault's own MCP server (see VaultClient.mcp_session) — not bespoke
vault-access code reimplemented for the agent.
"""

from __future__ import annotations

from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.prebuilt import create_react_agent

from app.ollama_client import get_chat_model
from app.vault_client import VaultClient

def _build_prompt(scope_path: str) -> str:
    scope_note = (
        f"The user has scoped this vault to the folder {scope_path!r} — only look inside it "
        f"(call vault_list with path={scope_path!r} first, not \"\")."
        if scope_path
        else "Call vault_list with path=\"\" first to see the real top-level folder names."
    )
    return (
        "You categorize a pasted study note into one of the user's existing "
        f"top-level vault folders. {scope_note} Never guess a folder that isn't in "
        "that list. Reply with ONLY the single best-matching folder name, or the "
        "word 'unsorted' if nothing genuinely fits. No other text in your reply."
    )


async def suggest_subject(
    client: VaultClient, text: str, model_name: str | None = None, scope_path: str = ""
) -> str:
    """Returns a real top-level (vault- or scope-relative) folder name, or
    'unsorted'. `scope_path` is the real/absolute vault_folder_path from
    Settings — MCP tool calls go straight to the plugin and know nothing
    about VaultClient.root_path, so the agent needs it spelled out."""
    async with client.mcp_session() as session:
        tools = await load_mcp_tools(session)
        agent_tools = [t for t in tools if t.name == "vault_list"]

        model = get_chat_model(model=model_name, temperature=0)
        agent = create_react_agent(model, agent_tools, prompt=_build_prompt(scope_path))

        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": f"Categorize this note:\n\n{text[:2000]}"}]}
        )
        reply = str(result["messages"][-1].content).lower()

    # Validate against the real folder list rather than trusting the model's
    # exact formatting — small local models don't always reply with just the
    # bare folder name, so a substring match is more robust than an exact one.
    # This goes through VaultClient's own REST methods, so it's automatically
    # scoped by root_path — no scope_path plumbing needed here.
    entries = await client.list_directory("")
    folders = {e[:-1] for e in entries if e.endswith("/")}
    for folder in folders:
        if folder.lower() in reply:
            return folder
    return "unsorted"
