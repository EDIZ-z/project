"""
LLM helpers for EDIZz search: roadmap + beginner tips.

Set one of:
  OPENAI_API_KEY  — uses model OPENAI_MODEL (default gpt-4o-mini)
  GEMINI_API_KEY  — uses model GEMINI_MODEL (default gemini-2.0-flash)

If neither is set, returns structured placeholder content so the app runs offline.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from django.conf import settings


def _strip_json_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _parse_llm_json(raw: str) -> dict[str, Any]:
    cleaned = _strip_json_fence(raw)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("LLM output is not a JSON object")
    return data


def _placeholder(skill: str, days: int = 30) -> dict[str, Any]:
    return {
        "roadmap_title": f"Master {skill} in {days} days",
        "roadmap": [
            f"Week 1: Foundations of {skill} — vocabulary, setup, and safety basics.",
            f"Week 2–3: Core practice routines with short daily sessions.",
            f"Week 4: Apply {skill} in a small real project or performance goal.",
        ],
        "tips": [
            "Practice a little every day instead of long rare sessions.",
            "Record yourself early; feedback accelerates improvement.",
            "Find one mentor or peer group for accountability.",
        ],
        "source": "placeholder",
    }


def generate_skill_guidance(skill: str, city: str | None = None) -> dict[str, Any]:
    """
    Returns dict with keys: roadmap_title, roadmap (list of str), tips (list of str), source.
    Optional city is passed to the model for light context only.
    """
    skill = (skill or "").strip()
    if not skill:
        return _placeholder("your skill")

    prompt = f"""You are an expert learning coach for EDIZz, a P2P skill-sharing platform.
The learner is interested in: "{skill}".
{f'Their city is: {city}.' if city else ''}

Respond with ONLY valid JSON (no markdown fences) using this exact shape:
{{
  "roadmap_title": "Master [Skill] in X days" (pick a realistic X between 14 and 90),
  "roadmap": ["step or week 1...", "step 2...", "at least 3 items"],
  "tips": ["specific tip for beginners 1", "tip 2", "tip 3", "tip 4"]
}}

Tips must be practical for absolute beginners. Roadmap items should be ordered and actionable."""

    openai_key = getattr(settings, "OPENAI_API_KEY", None) or os.environ.get("OPENAI_API_KEY")
    if openai_key:
        try:
            return _call_openai(prompt, openai_key)
        except Exception:
            pass

    gemini_key = getattr(settings, "GEMINI_API_KEY", None) or os.environ.get("GEMINI_API_KEY")
    if gemini_key:
        try:
            return _call_gemini(prompt, gemini_key)
        except Exception:
            pass

    return _placeholder(skill)


def _call_openai(prompt: str, api_key: str) -> dict[str, Any]:
    from openai import OpenAI

    model = getattr(settings, "OPENAI_MODEL", None) or os.environ.get(
        "OPENAI_MODEL", "gpt-4o-mini"
    )
    client = OpenAI(api_key=api_key)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You output only valid JSON for learning roadmaps.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.6,
    )
    raw = resp.choices[0].message.content or "{}"
    data = _parse_llm_json(raw)
    data["source"] = "openai"
    return _normalize_guidance(data)


def _call_gemini(prompt: str, api_key: str) -> dict[str, Any]:
    import google.generativeai as genai

    model_name = getattr(settings, "GEMINI_MODEL", None) or os.environ.get(
        "GEMINI_MODEL", "gemini-2.0-flash"
    )
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name)
    resp = model.generate_content(
        prompt,
        generation_config={"temperature": 0.6},
    )
    raw = (resp.text or "").strip()
    data = _parse_llm_json(raw)
    data["source"] = "gemini"
    return _normalize_guidance(data)


def _normalize_guidance(data: dict[str, Any]) -> dict[str, Any]:
    title = data.get("roadmap_title") or "Learning roadmap"
    roadmap = data.get("roadmap") or []
    tips = data.get("tips") or []
    if isinstance(roadmap, str):
        roadmap = [roadmap]
    if isinstance(tips, str):
        tips = [tips]
    roadmap = [str(x) for x in roadmap if str(x).strip()]
    tips = [str(x) for x in tips if str(x).strip()]
    return {
        "roadmap_title": str(title),
        "roadmap": roadmap,
        "tips": tips,
        "source": data.get("source", "llm"),
    }
