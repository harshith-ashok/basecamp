"""Thin wrapper around the Obsidian Local REST API plugin.

This is the only module (besides its future sibling ollama_client.py) allowed
to know the plugin's endpoint shapes and payload formats — see the
"Conventions" section of CLAUDE.md. Callers work with plain dicts/strings,
never with the plugin's request/response details directly.
"""

from __future__ import annotations

import asyncio
import json
import re
from contextlib import asynccontextmanager

import httpx
from lzstring import LZString
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.config import settings

# Excalidraw notes (Phase 0 finding): ordinary .md files with frontmatter
# `excalidraw-plugin: parsed`, scene JSON lz-string-compressed inside a
# `%% %%` comment block as a fenced ```compressed-json code block.
_EXCALIDRAW_BLOCK_RE = re.compile(r"```compressed-json\n(.*?)\n```", re.DOTALL)


class VaultUnreachableError(RuntimeError):
    """Raised when the Local REST API plugin cannot be reached, or errors out
    for a reason that isn't "this path doesn't exist" (see VaultNotFoundError).

    Every caller of VaultClient should catch this and degrade gracefully
    (e.g. serve cached/local data) rather than let it surface as a 500 —
    see the "vault unreachable" fallback requirement in CLAUDE.md.
    """


class VaultNotFoundError(RuntimeError):
    """Raised when the plugin responds 404 — the requested path doesn't exist.

    Distinct from VaultUnreachableError: this is a normal, expected outcome
    (a stale tree, a renamed file) and callers should surface it as their
    own 404, not treat it as "the vault is down".
    """


class VaultClient:
    def __init__(self, base_url: str | None = None, api_key: str | None = None) -> None:
        self._base_url = (base_url or settings.vault_api_url).rstrip("/")
        self._api_key = api_key or settings.vault_api_key
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers={"Authorization": f"Bearer {self._api_key}"},
            # The plugin's HTTPS server uses a self-signed cert generated on
            # first run; this is a local-only (127.0.0.1) connection.
            verify=False,
            timeout=10.0,
        )
        # The user's configured "vault folder" scope (Settings page,
        # `Settings.vault_folder_path`) — "" means the true vault root.
        # Kept in sync by main.py at startup and by the settings PATCH
        # endpoint whenever it changes. Every REST method below transparently
        # prepends it via `_scoped()`, so the rest of the app (Explorer,
        # matrix, dump/quiz saves, calendar, master note, ...) can work with
        # plain paths and never has to know scoping exists. MCP-based agent
        # tools (dump_categorizer, master_note_generator) are a deliberate
        # exception — MCP calls the plugin directly and knows nothing about
        # this attribute, so those call sites take an explicit real/absolute
        # path instead. See CLAUDE.md Phase 9 addendum.
        self.root_path: str = ""

    def _scoped(self, path: str) -> str:
        path = path.lstrip("/")
        root = self.root_path.strip("/")
        if not root:
            return path
        return f"{root}/{path}" if path else root

    async def aclose(self) -> None:
        await self._client.aclose()

    @asynccontextmanager
    async def mcp_session(self):
        """Yields an initialized MCP ClientSession against the plugin's own
        MCP server (same plugin, same API key, different endpoint) — this is
        the AI agent's toolset per CLAUDE.md's architecture principle #4,
        not a second vault-access implementation."""

        def insecure_http_client(headers=None, timeout=None, auth=None):
            kwargs: dict = {"follow_redirects": True, "verify": False}
            if timeout is not None:
                kwargs["timeout"] = timeout
            if headers is not None:
                kwargs["headers"] = headers
            if auth is not None:
                kwargs["auth"] = auth
            return httpx.AsyncClient(**kwargs)

        url = f"{self._base_url}/mcp/"
        headers = {"Authorization": f"Bearer {self._api_key}"}
        async with streamablehttp_client(url, headers=headers, httpx_client_factory=insecure_http_client) as (
            read,
            write,
            _,
        ):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session

    async def _request(self, method: str, url: str, **kwargs) -> httpx.Response:
        try:
            resp = await self._client.request(method, url, **kwargs)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise VaultNotFoundError(str(exc)) from exc
            raise VaultUnreachableError(str(exc)) from exc
        except httpx.HTTPError as exc:
            raise VaultUnreachableError(str(exc)) from exc
        return resp

    async def health(self) -> dict:
        resp = await self._request("GET", "/")
        return resp.json()

    async def list_directory(self, path: str = "", scoped: bool = True) -> list[str]:
        """Lists entries directly inside `path` (subfolders end in '/').
        `scoped=False` bypasses `root_path` — used to validate a *candidate*
        new scope against the true vault root before it's saved (see the
        Settings PATCH endpoint)."""
        target = self._scoped(path) if scoped else path.strip("/")
        url = f"/vault/{target}/" if target else "/vault/"
        resp = await self._request("GET", url)
        return resp.json()["files"]

    async def get_note(self, path: str, scoped: bool = True) -> dict:
        """Returns NoteJson: content, frontmatter, tags, stat, path, links, backlinks.
        `scoped=False` bypasses `root_path`, same meaning as on `list_directory`."""
        target = self._scoped(path) if scoped else path.strip("/")
        resp = await self._request(
            "GET",
            f"/vault/{target}",
            headers={"Accept": "application/vnd.olrapi.note+json"},
        )
        return resp.json()

    async def get_raw(self, path: str) -> bytes:
        """Returns raw file bytes — for non-markdown files (images, PDFs, ...)."""
        resp = await self._request("GET", f"/vault/{self._scoped(path)}")
        return resp.content

    async def write_note(self, path: str, content: str) -> None:
        """Creates a note or overwrites its full content."""
        await self._request(
            "PUT",
            f"/vault/{self._scoped(path)}",
            content=content.encode("utf-8"),
            headers={"Content-Type": "text/markdown"},
        )

    async def write_binary(self, path: str, data: bytes, content_type: str = "application/octet-stream") -> None:
        """Creates or overwrites a non-markdown file (image, PDF, ...)."""
        await self._request(
            "PUT",
            f"/vault/{self._scoped(path)}",
            content=data,
            headers={"Content-Type": content_type},
        )

    async def delete_note(self, path: str) -> None:
        await self._request("DELETE", f"/vault/{self._scoped(path)}")

    async def find_notes_with_frontmatter_field(self, field: str) -> list[str]:
        """Returns paths of notes with a truthy `frontmatter.<field>`, via the
        plugin's server-side JsonLogic search — avoids fetching every note in
        the vault just to check one field. The plugin searches the whole
        vault regardless of scope (JsonLogic search has no path parameter),
        so results are filtered to the configured scope and re-relativized
        to it afterward, same as every other method here."""
        query = {"!!": {"var": f"frontmatter.{field}"}}
        resp = await self._request(
            "POST",
            "/search/",
            content=json.dumps(query).encode(),
            headers={"Content-Type": "application/vnd.olrapi.jsonlogic+json"},
        )
        paths = [item["filename"] for item in resp.json()]
        root = self.root_path.strip("/")
        if not root:
            return paths
        prefix = f"{root}/"
        return [p[len(prefix):] for p in paths if p.startswith(prefix)]

    async def list_frontmatter_tags(self) -> list[str]:
        """Returns the distinct set of `frontmatter.tags` values used across
        every note in the configured scope — deliberately frontmatter tags
        only, not the plugin's merged tags+inline-hashtags view, since inline
        hashtags (e.g. a project name jotted mid-note) aren't a subject
        classification. Used to auto-create subjects from real vault
        conventions rather than requiring the user to type each one by hand
        in Settings."""
        paths = await self.find_notes_with_frontmatter_field("tags")
        notes = await asyncio.gather(*(self.get_note(p) for p in paths), return_exceptions=True)

        tags: set[str] = set()
        for note in notes:
            if isinstance(note, Exception):
                continue
            for tag in note.get("frontmatter", {}).get("tags") or []:
                if isinstance(tag, str) and tag.strip():
                    tags.add(tag.strip())
        return sorted(tags)

    async def gather_subject_introductions(self, scope_path: str) -> dict[str, str]:
        """For every direct subfolder of `scope_path` (a real/absolute vault
        path — the master-note agent is given this same value, see
        VaultClient's `root_path` note above), reads its Introduction.md if
        present and returns {subfolder_name: raw_markdown_body}.

        Fetched here directly, not via the AI agent's own tool calls: real
        Ollama/MCP models tested for master-note generation proved unreliable
        at chaining a vault_list-per-subfolder-then-vault_read-per-Introduction
        sequence on their own — either faking the tool call as plain text,
        stopping with an empty reply partway through the chain, or (worst)
        skipping tools entirely and inventing plausible-looking subject
        descriptions from nothing. Doing this deterministically in Python
        guarantees the descriptions handed to the model are always real and
        always complete, and removes the least reliable part of that chain
        from the model's job entirely."""
        entries = await self.list_directory(scope_path, scoped=False)
        subfolders = sorted(e[:-1] for e in entries if e.endswith("/"))

        async def _read(name: str) -> tuple[str, str | None]:
            folder = f"{scope_path.rstrip('/')}/{name}" if scope_path else name
            try:
                files = await self.list_directory(folder, scoped=False)
            except VaultNotFoundError:
                return name, None
            if "Introduction.md" not in files:
                return name, None
            try:
                note = await self.get_note(f"{folder}/Introduction.md", scoped=False)
            except VaultNotFoundError:
                return name, None
            return name, (note.get("content") or "").strip()

        results = await asyncio.gather(*(_read(name) for name in subfolders))
        return {name: content for name, content in results if content}

    async def get_excalidraw_scene(self, path: str) -> dict | None:
        """Returns the decompressed Excalidraw scene ({elements, appState, ...})
        for a note carrying `excalidraw-plugin: parsed` frontmatter, or None if
        `path` isn't an Excalidraw note / its scene data couldn't be parsed."""
        note = await self.get_note(path)
        if note.get("frontmatter", {}).get("excalidraw-plugin") != "parsed":
            return None

        match = _EXCALIDRAW_BLOCK_RE.search(note["content"])
        if not match:
            return None

        b64 = re.sub(r"\s+", "", match.group(1))
        decompressed = LZString().decompressFromBase64(b64)
        if not decompressed:
            return None
        return json.loads(decompressed)

    async def open_in_obsidian(self, path: str) -> None:
        """Asks the running Obsidian app to open `path` as a new tab."""
        await self._request("POST", f"/open/{self._scoped(path)}")

    async def search_simple(self, query: str, context_length: int = 100) -> list[dict]:
        resp = await self._request(
            "POST",
            "/search/simple/",
            params={"query": query, "contextLength": context_length},
        )
        return resp.json()

    async def get_tree(self, path: str = "", max_depth: int = 6) -> dict:
        """Recursively builds a folder/file tree rooted at `path`.

        Sibling subfolders are fetched concurrently at each depth level.
        """
        entries = await self.list_directory(path)
        folder_names = sorted(e[:-1] for e in entries if e.endswith("/"))
        file_names = sorted(e for e in entries if not e.endswith("/"))

        children: list[dict] = []
        if max_depth > 0 and folder_names:
            subtrees = await asyncio.gather(
                *(
                    self.get_tree(f"{path.rstrip('/')}/{name}".lstrip("/"), max_depth - 1)
                    for name in folder_names
                )
            )
            children.extend(subtrees)

        children.extend(
            {
                "name": name,
                "type": "file",
                "path": f"{path.rstrip('/')}/{name}".lstrip("/"),
            }
            for name in file_names
        )

        return {
            "name": path.rstrip("/").rsplit("/", 1)[-1] if path else "",
            "type": "folder",
            "path": path.rstrip("/"),
            "children": children,
        }
