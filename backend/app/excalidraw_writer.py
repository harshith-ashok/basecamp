"""Builds a real Excalidraw scene from Canvas page strokes/shapes, and
wraps it in the exact note shape Phase 0 found real Excalidraw notes use
in this vault: frontmatter `excalidraw-plugin: parsed`, scene JSON
lz-string-compressed into a `compressed-json` fence inside a `%% %%`
comment block. Cross-language compatibility (Python's lzstring producing
bytes Obsidian's JS lz-string can decompress, and vice versa) was
verified directly before writing this — see CLAUDE.md Phase 11.
"""

from __future__ import annotations

import json
import random
import time

from lzstring import LZString

# A fresh, empty-canvas appState — modeled directly on a real Excalidraw
# note's appState found in this vault during Phase 0 (scroll/zoom reset to
# a neutral starting view rather than copying the original file's pan
# position).
_APP_STATE_TEMPLATE = {
    "theme": "light",
    "viewBackgroundColor": "#ffffff",
    "currentItemStrokeColor": "#1e1e1e",
    "currentItemBackgroundColor": "transparent",
    "currentItemFillStyle": "solid",
    "currentItemStrokeWidthKey": "medium",
    "currentItemRoughness": 1,
    "currentItemOpacity": 100,
    "currentItemFontFamily": 5,
    "currentItemFontSize": 20,
    "currentItemTextAlign": "left",
    "scrollX": 0,
    "scrollY": 0,
    "zoom": {"value": 1},
    "gridSize": 20,
    "gridStep": 5,
    "gridModeEnabled": False,
}


def _rand_id() -> str:
    return "".join(random.choices("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=16))


def _base_element_fields(color: str, weight: int) -> dict:
    now_ms = int(time.time() * 1000)
    return {
        "id": _rand_id(),
        "angle": 0,
        "strokeColor": color,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": weight,
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "groupIds": [],
        "frameId": None,
        "roundness": None,
        "seed": random.randint(1, 2**31 - 1),
        "version": 1,
        "versionNonce": random.randint(1, 2**31 - 1),
        "isDeleted": False,
        "boundElements": None,
        "updated": now_ms,
        "link": None,
        "locked": False,
    }


def stroke_to_element(stroke: dict) -> dict | None:
    """Converts one frontend-captured stroke/shape into a real Excalidraw
    element. `stroke` shapes:
      - pen/line: {tool, color, weight, points: [[x, y], ...]}
      - rect/ellipse: {tool, color, weight, x, y, width, height}
    """
    tool = stroke.get("tool")
    color = stroke.get("color", "#1e1e1e")
    weight = int(stroke.get("weight", 2))

    if tool in ("pen", "line"):
        points = stroke.get("points") or []
        if len(points) < 2:
            return None
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        min_x, min_y = min(xs), min(ys)
        max_x, max_y = max(xs), max(ys)
        element = _base_element_fields(color, weight)
        element.update(
            {
                "type": "freedraw" if tool == "pen" else "line",
                "x": min_x,
                "y": min_y,
                "width": max(max_x - min_x, 1),
                "height": max(max_y - min_y, 1),
                "points": [[p[0] - min_x, p[1] - min_y] for p in points],
            }
        )
        if tool == "pen":
            element["pressures"] = []
            element["simulatePressure"] = True
            element["lastCommittedPoint"] = None
        return element

    if tool in ("rect", "ellipse"):
        x, y = stroke.get("x", 0), stroke.get("y", 0)
        width, height = stroke.get("width", 1), stroke.get("height", 1)
        # Excalidraw expects a non-negative width/height with x/y as the
        # top-left corner — normalize in case the user dragged up/left.
        norm_x = min(x, x + width)
        norm_y = min(y, y + height)
        element = _base_element_fields(color, weight)
        element.update(
            {
                "type": "rectangle" if tool == "rect" else "ellipse",
                "x": norm_x,
                "y": norm_y,
                "width": max(abs(width), 1),
                "height": max(abs(height), 1),
            }
        )
        return element

    return None


def build_scene(strokes: list[dict]) -> dict:
    elements = [el for el in (stroke_to_element(s) for s in strokes) if el is not None]
    return {
        "type": "excalidraw",
        "version": 2,
        "source": "https://basecamp.local/canvas",
        "elements": elements,
        "appState": dict(_APP_STATE_TEMPLATE),
        "files": {},
    }


def build_note_content(strokes: list[dict]) -> str:
    scene = build_scene(strokes)
    compressed = LZString().compressToBase64(json.dumps(scene))
    return (
        "---\n\n"
        "excalidraw-plugin: parsed\n"
        "tags: [excalidraw]\n\n"
        "---\n"
        "==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠=="
        " You can decompress Drawing data with the command palette:"
        " 'Decompress current Excalidraw file'. For more info check in plugin settings under 'Saving'\n\n\n"
        "# Excalidraw Data\n\n"
        "## Text Elements\n\n"
        "%%\n"
        "## Drawing\n"
        "```compressed-json\n"
        f"{compressed}\n"
        "```\n"
        "%%"
    )
