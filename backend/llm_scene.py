"""Describe-it: a model key writes a scene, otherwise a card is picked from the words."""

from __future__ import annotations

import ast
import os
import re

import httpx

from backend.gallery import defaults_for

_ALLOWED_MODULES = {"manimgx", "numpy"}
_BANNED_CALLS = {"eval", "exec", "open", "compile", "__import__", "input"}

_COLORS = {
    "green": "#C6FF4A",
    "white": "#F4F4F4",
    "red": "#FF5A5A",
    "cyan": "#7EE7FF",
    "blue": "#7EB6FF",
    "amber": "#FFC14A",
    "gold": "#FFC14A",
    "magenta": "#FF7AD9",
    "pink": "#FF8AD4",
    "orange": "#FF9A3C",
}

_RULES = [
    (["lorenz", "attractor", "butterfly", "chaos"], "lorenz"),
    (["hopf", "fibration"], "hopf"),
    (["fourier", "epicycle", "rotating arrow"], "fourier"),
    (["dot", "particle", "cloud", "dust", "stars"], "dots"),
    (["helicoid", "catenoid"], "helicoid"),
    (["kinetic", "lyric", "title card", "letters"], "kinetic"),
    (["metatron"], "sacred"),
    (["merkaba", "star tetra"], "sacred"),
    (["tesseract", "hypercube"], "sacred"),
    (["torus", "knot"], "sacred"),
    (["sacred", "geometry", "wireframe"], "sacred"),
]


def _figure(text: str) -> str | None:
    if "merkaba" in text or "star tetra" in text:
        return "merkaba"
    if "tesseract" in text or "hypercube" in text:
        return "tesseract"
    if "torus" in text or "knot" in text:
        return "torus"
    if "metatron" in text:
        return "metatron"
    return None


def _shape(text: str) -> str | None:
    for name in ("torus", "helix", "disk", "sphere"):
        if name in text:
            return name
    return None


def match_template(prompt: str) -> dict:
    text = prompt.lower()
    best_id = ""
    best_score = 0
    for words, card_id in _RULES:
        score = sum(1 for word in words if word in text)
        if score > best_score:
            best_score = score
            best_id = card_id
    quoted = re.findall(r"[\"']([^\"']{1,40})[\"']", prompt)
    word_match = re.search(
        r"(?:word|text|name|title|draw)\s+[\"']?([A-Za-z0-9][A-Za-z0-9 ]{0,28})",
        prompt,
        re.I,
    )
    phrase = quoted[0] if quoted else (word_match.group(1).strip() if word_match else "")
    if best_score == 0:
        best_id = "fourier" if phrase or len(prompt.split()) <= 4 else "sacred"
    params = defaults_for(best_id)
    if best_id == "sacred":
        figure = _figure(text)
        if figure:
            params["figure"] = figure
    if best_id == "dots":
        shape = _shape(text)
        if shape:
            params["shape"] = shape
    if best_id in {"fourier", "kinetic"} and phrase:
        params["text"] = phrase[:40]
    elif best_id == "fourier" and best_score == 0:
        params["text"] = prompt.strip().strip(".")[:40] or "redacted"
    for name, hex_color in _COLORS.items():
        if name in text:
            params["color"] = hex_color
            break
    if "slow" in text:
        params["speed"] = 0.4
    elif "fast" in text:
        params["speed"] = 1.6
    note = (
        f"No model key is set, so this matched the {best_id} card."
        if not llm_ready()
        else f"Using the {best_id} card."
    )
    return {"mode": "template", "scene": best_id, "params": params, "note": note}


def llm_ready() -> bool:
    return bool(
        os.environ.get("OPENAI_API_KEY")
        or os.environ.get("ANTHROPIC_API_KEY")
        or os.environ.get("REDACTED_LLM_API_KEY")
    )


def check_code(code: str) -> str:
    if len(code) > 20_000:
        raise ValueError("That scene is too long.")
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise ValueError(f"The scene is not valid Python: {exc.msg}") from exc
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in _ALLOWED_MODULES:
                    raise ValueError(f"Only manimgx and numpy are allowed, not {root}.")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root not in _ALLOWED_MODULES:
                raise ValueError(f"Only manimgx and numpy are allowed, not {root}.")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _BANNED_CALLS:
                raise ValueError(f"{node.func.id}() is not allowed in a scene.")
    match = re.search(r"class\s+(\w+)\s*\(", code)
    if not match:
        raise ValueError("The scene needs a class.")
    if "manimgx" not in code:
        raise ValueError("The scene has to use manimgx.")
    return match.group(1)


def _extract_code(text: str) -> str:
    fenced = re.search(r"```(?:python)?\s*(.*?)```", text, re.S)
    return (fenced.group(1) if fenced else text).strip()


def write_scene(prompt: str, duration: float) -> dict:
    system = (
        "You write one ManimGX scene for a glitch artist.\n"
        "Rules:\n"
        "- import manimgx as m. You may import numpy as np. No other imports.\n"
        "- Exactly one scene class.\n"
        "- Black background, line art (stroke, fill_opacity 0) so glitch effects have edges.\n"
        "- Keep mobjects inside x [-3.2, 3.2] and y [-3.2, 3.2].\n"
        f"- About {duration:.1f} seconds, using self.play and self.wait only.\n"
        "- No files, no network, no audio, no eval, no open.\n"
        "- Output only the python source.\n"
        "Example:\n"
        "import manimgx as m\n"
        "class Described(m.Scene):\n"
        "    def construct(self) -> None:\n"
        "        ring = m.Circle(radius=2, color=m.ManimColor('#C6FF4A'), stroke_width=3, fill_opacity=0)\n"
        "        self.play(m.Create(ring), run_time=1.2)\n"
        "        self.play(m.Rotate(ring, m.PI), run_time=2)\n"
    )
    code = _extract_code(_complete(system, prompt))
    class_name = check_code(code)
    return {
        "mode": "llm",
        "scene": "custom",
        "params": {},
        "code": code,
        "class_name": class_name,
        "note": "A model wrote this scene. It is checked, then rendered.",
    }


def _complete(system: str, prompt: str) -> str:
    custom_key = os.environ.get("REDACTED_LLM_API_KEY")
    custom_base = os.environ.get("REDACTED_LLM_BASE_URL")
    if custom_key and custom_base:
        return _openai_compatible(
            custom_base.rstrip("/"),
            custom_key,
            os.environ.get("REDACTED_LLM_MODEL", "gpt-4o-mini"),
            system,
            prompt,
        )
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        return _openai_compatible(
            "https://api.openai.com/v1",
            openai_key,
            os.environ.get("REDACTED_LLM_MODEL", "gpt-4o-mini"),
            system,
            prompt,
        )
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
    if anthropic_key:
        model = os.environ.get("REDACTED_LLM_MODEL", "claude-3-5-haiku-latest")
        response = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": anthropic_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": 1800,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=45,
        )
        response.raise_for_status()
        parts = response.json().get("content") or []
        return "".join(part.get("text", "") for part in parts if isinstance(part, dict))
    raise RuntimeError("No model key is set.")


def _openai_compatible(base: str, key: str, model: str, system: str, prompt: str) -> str:
    response = httpx.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {key}", "content-type": "application/json"},
        json={
            "model": model,
            "temperature": 0.4,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        },
        timeout=45,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
