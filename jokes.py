"""Fun developer, classroom, and multilingual jokes module for STW Lang 2.0 (stwJokes)."""

from __future__ import annotations

import os
import random
from typing import Any

from stw_lang.modules.base import BaseModule


_BUILT_IN_JOKES: dict[str, list[str]] = {
    "programming": [
        "Why do programmers prefer dark mode? Because light attracts bugs.",
        "There are 10 types of people in the world: those who understand binary, and those who don't.",
        "A SQL query walks into a bar, walks up to two tables, and asks: 'Can I join you?'",
        "['hip', 'hip'] — (hip hip array!)",
        "Debugging: Being the detective in a crime movie where you are also the murderer.",
        "It works on my machine! Then we'll ship your machine.",
    ],
    "python": [
        "Why did the Python programmer wear glasses? Because they couldn't C#.",
        "In Python, you don't need curly braces—just emotional support from indentation.",
        "import antigravity — still the fastest way to deploy a weekend project.",
    ],
    "teacher&students": [
        "Teacher: 'Why are you late?' Student: 'Because of the sign on the road.' Teacher: 'What sign?' Student: 'School Ahead, Go Slow!'",
        "Teacher: 'If I have 5 apples in one hand and 6 in the other, what do I have?' Student: 'Really big hands, sir!'",
        "Teacher: 'Name two pronouns.' Student: 'Who, me?' Teacher: 'Correct, sit down!'",
    ],
    "hindi-lang": [
        "Teacher: 'Batao, bijli kahan se aati hai?' Student: 'Sir, mamaji ke ghar se—jab bhi wahan se phone aata hai, papa kehte hain lo phir bijli gir gayi!'",
        "Programmer dost se: 'Bhai zindagi mein koi error nahi chahiye.' Dost: 'Toh code likhna band kar de, na rahega code na aayega bug!'",
        "Teacher: 'Tumhari handwriting itni kharab kyun hai?' Student: 'Sir, doctor banne ki practice abhi se kar raha hoon!'",
    ],
    "hindi-teacher&students": [
        "Teacher: 'Agar tumhare paas 10 laddoo hain aur koi tumse 4 maang le, toh kitne bachenge?' Pappu: 'Sir, 10 ke 10! Jabardasti thodi hai!'",
        "Teacher: 'Aaj tum school der se kyun aaye?' Student: 'Sir, mummy-papa lad rahe the.' Teacher: 'Toh tum kyun ruke?' Student: 'Mera ek joota mummy ke haath mein tha aur doosra papa ke!'",
        "Teacher: 'Kal homework kyun nahi kiya?' Student: 'Sir, light chali gayi thi.' Teacher: 'Toh mombatti jala lete!' Student: 'Matchis pooja ghar mein thi, aur main bina nahaye wahan ja nahi sakta tha!'",
    ],
}


class STWJokes(BaseModule):
    """Selective module providing tweakable built-in and AI-generated humor."""

    name = "stwJokes"
    description = "Tweakable developer, classroom, and multilingual joke generator."

    def __init__(self) -> None:
        super().__init__()
        self._history: list[str] = []

    def load(self, runtime: Any) -> None:
        self.loaded = True
        if runtime is not None and hasattr(runtime, "register_module_instance"):
            runtime.register_module_instance(self.name, self)

    def get_joke(
            self,
            topic: str = "",
            flags: list[str] | None = None,
            use_llm: bool | None = None,
    ) -> str:
        """Return a joke tailored to optional topic and --flag modifiers."""
        clean_topic = (topic or "").strip()
        clean_flags = [f.strip().lstrip("-").lower() for f in (flags or []) if f.strip()]

        llm_active = (
            use_llm
            if use_llm is not None
            else os.getenv("STW_LLM_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
        )

        # 1. When LLM ON, let Sobha AI combine the topic + all tweakable flags dynamically
        if llm_active and (clean_topic or clean_flags):
            ai_joke = self._generate_ai_joke(topic=clean_topic, flags=clean_flags)
            if ai_joke:
                self._history.append(ai_joke)
                return ai_joke

        # 2. Offline fallback: match combined flags -> single flag -> topic -> general pool
        pool = self._resolve_offline_pool(clean_topic.lower(), clean_flags)
        candidates = [j for j in pool if not self._history or j != self._history[-1]] or pool
        chosen = random.choice(candidates)
        self._history.append(chosen)
        return chosen

    def _resolve_offline_pool(self, topic: str, flags: list[str]) -> list[str]:
        has_hindi = any(f in {"hindi", "hindi-lang", "hi"} for f in flags)
        has_school = any(f in {"teacher&students", "teacher-students", "school", "classroom"} for f in flags)

        if has_hindi and has_school:
            return _BUILT_IN_JOKES["hindi-teacher&students"]
        if has_hindi:
            return _BUILT_IN_JOKES["hindi-lang"]
        if has_school:
            return _BUILT_IN_JOKES["teacher&students"]

        for f in flags:
            if f in _BUILT_IN_JOKES:
                return _BUILT_IN_JOKES[f]

        if topic in _BUILT_IN_JOKES:
            return _BUILT_IN_JOKES[topic]

        return [joke for items in _BUILT_IN_JOKES.values() for joke in items]

    def _generate_ai_joke(self, topic: str, flags: list[str]) -> str | None:
        """Generate a clean 1-3 line joke via Sobha AI obeying all --flag tweaks."""
        try:
            from stw_lang.llm_refiner import LLMRefiner

            refiner = LLMRefiner()
            if not refiner.config.enabled:
                return None

            flag_rules: list[str] = []
            for f in flags:
                if f in {"hindi", "hindi-lang", "hi"}:
                    flag_rules.append("Write the joke in natural conversational Hindi (Roman/Hinglish or Devanagari).")
                elif f in {"teacher&students", "teacher-students", "classroom"}:
                    flag_rules.append("Make it a funny classroom banter joke between a Teacher and Students.")
                elif f in {"short", "one-liner"}:
                    flag_rules.append("Keep it to a punchy one-liner.")
                else:
                    flag_rules.append(f"Apply style/theme modifier: '{f}'.")

            modifier_text = "\n".join(f"- {r}" for r in flag_rules) if flag_rules else "- Keep it witty and developer/student friendly."
            subject_text = topic if topic else "general everyday or tech humor"

            system_prompt = (
                "You are Sobha, the witty assistant inside STW Lang 2.0 by Santosh TechWorks.\n"
                "Tell ONE clean, clever joke based on the requested topic and modifiers.\n"
                f"Modifiers:\n{modifier_text}\n"
                "Output ONLY the joke text—no intro, no quotes, no commentary."
            )
            result = refiner._chat(
                system_prompt=system_prompt,
                user_prompt=f"Topic: {subject_text}",
                max_tokens=160,
            )
            return result.strip() or None
        except Exception:
            return None