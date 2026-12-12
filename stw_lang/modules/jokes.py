"""Local-first seed bank + Sobha AI fallback jokes module for STW Lang 2.0 (stwJokes)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import random
from typing import Any


_FLAG_TO_CATEGORY: dict[str, str] = {
    "programming": "programming",
    "code": "programming",
    "python": "python",
    "py": "python",
    "math": "mathematics",
    "maths": "mathematics",
    "mathematics": "mathematics",
    "teacher&students": "teacher_students",
    "teacher-students": "teacher_students",
    "teacher_students": "teacher_students",
    "classroom": "teacher_students",
    "school": "teacher_students",
    "science": "science",
    "physics": "science",
    "chemistry": "science",
    "biology": "science",
    "mom&son": "mom_son",
    "mom-son": "mom_son",
    "mom_son": "mom_son",
    "mummy-beta": "mom_son",
    "exam": "school_exams",
    "exams": "school_exams",
    "school_exams": "school_exams",
    "school-exams": "school_exams",
    "logic": "logic",
    "pun": "logic",
    "ai": "technology_ai",
    "tech": "technology_ai",
    "technology": "technology_ai",
    "technology_ai": "technology_ai",
}

_LANGUAGE_FLAGS: dict[str, str] = {
    "en": "en",
    "eng": "en",
    "english": "en",
    "hindi": "hinglish",
    "hindi-lang": "hinglish",
    "hi": "hinglish",
    "hinglish": "hinglish",
}

_HINGLISH_ALIASES: set[str] = {"hinglish", "hindi", "hi", "hindi-lang"}
_ENGLISH_ALIASES: set[str] = {"en", "eng", "english"}

_BUILTIN_HINGLISH_FALLBACKS: list[dict[str, Any]] = [
    {
        "id": "builtin_hi_1",
        "category": "mom_son",
        "language": "hinglish",
        "tags": ["hinglish", "mom_son"],
        "text": "Mummy: “Subah se phone mein kya ghusa hua hai?” Beta: “Mummy, cloud computing seekh raha hoon.” Mummy: “Barish hone wali hai, pehle chhat se kapde utaar ke aa!”",
    },
    {
        "id": "builtin_hi_2",
        "category": "teacher_students",
        "language": "hinglish",
        "tags": ["hinglish", "teacher_students"],
        "text": "Teacher: “Batao, agar tumhare paas 10 chocolates hain aur tumhara dost 5 maang le, toh kitni bachengi?” Student: “Sir, 10 hi bachengi... mera dost maang toh sakta hai, par main dunga thodi!”",
    },
    {
        "id": "builtin_hi_3",
        "category": "programming",
        "language": "hinglish",
        "tags": ["hinglish", "programming", "code"],
        "text": "Programmer ka sabse bada jhooth: “Bas 2 minute mein bug fix karke push karta hoon.” Agle din subah 4 baje tak StackOverflow khula rehta hai.",
    },
    {
        "id": "builtin_hi_4",
        "category": "school_exams",
        "language": "hinglish",
        "tags": ["hinglish", "school_exams"],
        "text": "Exam hall mein paper dekh ke student ne socha: “Yeh syllabus ka hai ya out-of-syllabus ka, ya phir main hi out-of-syllabus paida ho gaya hoon?”",
    },
]


class STWJokes:
    """Selective module serving jokes from stwjokes.json with optional Sobha AI fallback."""

    name = "stwJokes"
    description = "Local-first seed joke bank with tweakable flags and Sobha AI fallback."

    def __init__(self, json_path: Path | None = None) -> None:
        self.loaded = False
        self._json_path = json_path
        self._bank_data: dict[str, Any] | None = None
        self._recent_ids: list[str] = []

    def load(self, runtime: Any = None) -> None:
        self.loaded = True
        self._ensure_loaded()
        if runtime is not None and hasattr(runtime, "register_module_instance"):
            runtime.register_module_instance(self.name, self)

    def _find_json_file(self) -> Path | None:
        if self._json_path and self._json_path.is_file():
            return self._json_path

        module_dir = Path(__file__).resolve().parent
        pkg_dir = module_dir.parent
        candidates = [
            pkg_dir / "assets" / "stwjokes.json",
            module_dir / "stwjokes.json",
            pkg_dir / "stwjokes.json",
            Path.cwd() / "stwjokes.json",
            Path.cwd() / "assets" / "stwjokes.json",
            ]
        for path in candidates:
            if path.is_file():
                return path
        return None

    def _ensure_loaded(self) -> dict[str, Any]:
        if self._bank_data is not None:
            return self._bank_data

        path = self._find_json_file()
        if path is not None:
            try:
                self._bank_data = json.loads(path.read_text(encoding="utf-8"))
                return self._bank_data
            except Exception:
                pass

        self._bank_data = {
            "defaults": {
                "enabled": True,
                "allow_model_fallback": True,
                "prefer_local": True,
                "avoid_recent_duplicates": True,
            },
            "jokes": [],
        }
        return self._bank_data

    def get_joke(
            self,
            topic: str = "",
            flags: list[str] | None = None,
            use_llm: bool | None = None,
    ) -> str:
        """Return a joke prioritizing stwjokes.json, falling back to Sobha AI only when needed."""
        bank = self._ensure_loaded()
        defaults = bank.get("defaults") or {}
        jokes: list[dict[str, Any]] = list(bank.get("jokes") or [])

        clean_topic = (topic or "").strip()
        clean_flags = [f.strip().lstrip("-").lower() for f in (flags or []) if f.strip()]

        force_ai = any(f in {"ai", "llm", "fresh", "generate"} for f in clean_flags)
        force_local = any(f in {"local", "offline", "seed"} for f in clean_flags)

        target_lang: str | None = None
        target_category: str | None = None
        extra_tags: list[str] = []

        for f in clean_flags:
            if f in {"ai", "llm", "fresh", "generate", "local", "offline", "seed"}:
                continue
            if f in _LANGUAGE_FLAGS:
                target_lang = _LANGUAGE_FLAGS[f]
            elif f in _FLAG_TO_CATEGORY:
                target_category = _FLAG_TO_CATEGORY[f]
            else:
                extra_tags.append(f)

        if clean_topic:
            topic_key = clean_topic.lower().replace(" ", "_")
            if not target_lang and topic_key in _LANGUAGE_FLAGS:
                target_lang = _LANGUAGE_FLAGS[topic_key]
                clean_topic = ""
            elif not target_category and topic_key in _FLAG_TO_CATEGORY:
                target_category = _FLAG_TO_CATEGORY[topic_key]

        # Ensure Hinglish jokes always exist in the local pool even if stwjokes.json lacks them
        if target_lang == "hinglish":
            has_local_hinglish = any(self._matches_language(j, "hinglish") for j in jokes)
            if not has_local_hinglish:
                jokes.extend(_BUILTIN_HINGLISH_FALLBACKS)

        prefer_local = bool(defaults.get("prefer_local", True)) and not force_ai
        allow_fallback = bool(defaults.get("allow_model_fallback", True)) and not force_local
        avoid_dupes = bool(defaults.get("avoid_recent_duplicates", True))

        llm_env_on = (
            use_llm
            if use_llm is not None
            else os.getenv("STW_LLM_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
        )

        # 1. Local JSON bank lookup first (zero model strain)
        if prefer_local and jokes:
            matches = self._filter_local_jokes(
                jokes=jokes,
                category=target_category,
                language=target_lang,
                topic=clean_topic,
                tags=extra_tags,
            )
            if matches:
                chosen = self._pick_non_duplicate(matches, avoid_dupes=avoid_dupes)
                return str(chosen.get("text", "")).strip()

        # 2. Model fallback only if local had no match (or --ai was requested) and LLM is enabled
        if allow_fallback and llm_env_on:
            ai_joke = self._generate_ai_joke(
                topic=clean_topic,
                category=target_category,
                language=target_lang,
                flags=clean_flags,
            )
            if ai_joke:
                return ai_joke

        # 3. Last-resort fallback: preserve target_lang strictly if requested
        if jokes:
            relaxed = self._filter_local_jokes(
                jokes=jokes,
                category=target_category,
                language=target_lang,
                topic="",
                tags=[],
            )
            if not relaxed and target_lang:
                relaxed = self._filter_local_jokes(
                    jokes=jokes,
                    category=None,
                    language=target_lang,
                    topic="",
                    tags=[],
                )
            if not relaxed and not target_lang:
                relaxed = jokes

            if relaxed:
                chosen = self._pick_non_duplicate(relaxed, avoid_dupes=avoid_dupes)
                return str(chosen.get("text", "")).strip()

        if target_lang == "hinglish":
            chosen = self._pick_non_duplicate(_BUILTIN_HINGLISH_FALLBACKS, avoid_dupes=avoid_dupes)
            return str(chosen.get("text", "")).strip()

        return "Why do programmers prefer dark mode? Because light attracts bugs."

    def _matches_language(self, joke: dict[str, Any], target_lang: str) -> bool:
        lang_val = str(joke.get("language", "")).strip().lower()
        cat_val = str(joke.get("category", "")).strip().lower()
        tags = {str(t).strip().lower() for t in (joke.get("tags") or [])}

        if target_lang == "hinglish":
            return (
                    lang_val in _HINGLISH_ALIASES
                    or cat_val in _HINGLISH_ALIASES
                    or bool(tags & _HINGLISH_ALIASES)
            )
        if target_lang == "en":
            # Treat unspecified language as English only if it isn't tagged Hinglish/Hindi
            if not lang_val:
                return not (cat_val in _HINGLISH_ALIASES or bool(tags & _HINGLISH_ALIASES))
            return lang_val in _ENGLISH_ALIASES
        return lang_val == target_lang

    def _filter_local_jokes(
            self,
            jokes: list[dict[str, Any]],
            category: str | None,
            language: str | None,
            topic: str,
            tags: list[str],
    ) -> list[dict[str, Any]]:
        results = jokes

        if language:
            results = [j for j in results if self._matches_language(j, language)]
            if not results:
                return []

        if category:
            results = [
                j
                for j in results
                if str(j.get("category", "")).lower() == category
                   or category in [str(t).lower() for t in (j.get("tags") or [])]
            ]

        if tags:
            for tag in tags:
                results = [
                    j
                    for j in results
                    if tag in [str(t).lower() for t in (j.get("tags") or [])]
                       or tag in str(j.get("text", "")).lower()
                ]

        if topic and not category:
            kw = topic.lower()
            results = [
                j
                for j in results
                if kw in str(j.get("text", "")).lower()
                   or kw in str(j.get("category", "")).lower()
                   or any(kw in str(t).lower() for t in (j.get("tags") or []))
            ]

        return results

    def _pick_non_duplicate(self, pool: list[dict[str, Any]], avoid_dupes: bool) -> dict[str, Any]:
        if avoid_dupes and len(pool) > 1:
            recent_window = set(self._recent_ids[-20:])
            fresh = [j for j in pool if j.get("id") not in recent_window]
            if fresh:
                pool = fresh

        chosen = random.choice(pool)
        joke_id = chosen.get("id")
        if joke_id:
            self._recent_ids.append(str(joke_id))
            if len(self._recent_ids) > 50:
                self._recent_ids = self._recent_ids[-50:]
        return chosen

    def _generate_ai_joke(
            self,
            topic: str,
            category: str | None,
            language: str | None,
            flags: list[str],
    ) -> str | None:
        """Fallback to Sobha AI only when local bank has no match or --ai is passed."""
        from stw_lang.llm_refiner import LLMRefiner

        refiner = LLMRefiner()
        if not refiner.config.enabled:
            return None

        rules: list[str] = []
        if language == "hinglish":
            rules.append(
                "MUST write the joke in natural conversational Hinglish (Hindi + English mix in Roman script). Do NOT write pure English."
            )
        if category == "teacher_students":
            rules.append("Format it as a clean, funny dialogue between a Teacher and a Student.")
        elif category == "mom_son":
            rules.append("Format it as a relatable, funny dialogue between Mom/Mummy and Son/Beta.")
        elif category:
            rules.append(f"Theme/Category: {category}.")

        for f in flags:
            if f not in _LANGUAGE_FLAGS and f not in _FLAG_TO_CATEGORY and f not in {"ai", "llm", "fresh", "generate"}:
                rules.append(f"Apply modifier: '{f}'.")

        modifier_block = "\n".join(f"- {r}" for r in rules) if rules else "- Keep it clean, witty, and family-friendly."
        subject = topic or category or "students, coding, or everyday life"

        system_prompt = (
            "You are Sobha, the witty assistant inside STW Lang 2.0 by Santosh TechWorks.\n"
            "Tell ONE short, clean, family-friendly joke (1-3 sentences).\n"
            f"Rules:\n{modifier_block}\n"
            "Output ONLY the joke text—no preamble, no quotes, no commentary."
        )
        return refiner.generate_text(
            system_prompt=system_prompt,
            user_prompt=f"Topic: {subject}",
            max_tokens=140,
            temperature=0.7,
        )