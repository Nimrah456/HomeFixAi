"""Unified LLM provider wrapper (Groq / OpenAI-compatible) with deterministic grounded fallback."""

import json
from typing import Any, Optional

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger


logger = get_logger(__name__)


class LLMService:
    """Provides grounded narrative synthesis using Groq/OpenAI when keys exist, or deterministic synthesis offline."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def active_provider_name(self) -> str:
        if self.settings.groq_api_key:
            return f"groq:{self.settings.llm_model}"
        if self.settings.openai_api_key:
            return "openai:gpt-4o-mini"
        return "deterministic-grounded-engine"

    def generate_grounded_narrative(
        self,
        *,
        user_message: str,
        appliance_category: str,
        brand: str,
        model_number: str,
        ranked_causes: list[dict[str, Any]],
        safety_mandate: dict[str, Any],
        citations: list[dict[str, Any]],
        follow_up_questions: list[str],
        dispatch_decision: str,
    ) -> tuple[str, str]:
        """Return (narrative_markdown, provider_used). Never fabricates unretrieved citations."""
        if self.settings.groq_api_key:
            try:
                text = self._call_groq(
                    user_message=user_message,
                    appliance_category=appliance_category,
                    brand=brand,
                    model_number=model_number,
                    ranked_causes=ranked_causes,
                    safety_mandate=safety_mandate,
                    citations=citations,
                    dispatch_decision=dispatch_decision,
                )
                if text:
                    return text, f"groq:{self.settings.llm_model}"
            except Exception as exc:
                logger.warning("Groq LLM call failed; falling back to deterministic synthesis: %s", exc)

        if self.settings.openai_api_key:
            try:
                text = self._call_openai(
                    user_message=user_message,
                    appliance_category=appliance_category,
                    brand=brand,
                    model_number=model_number,
                    ranked_causes=ranked_causes,
                    safety_mandate=safety_mandate,
                    citations=citations,
                    dispatch_decision=dispatch_decision,
                )
                if text:
                    return text, "openai:gpt-4o-mini"
            except Exception as exc:
                logger.warning("OpenAI LLM call failed; falling back to deterministic synthesis: %s", exc)

        return (
            self._deterministic_narrative(
                appliance_category=appliance_category,
                brand=brand,
                model_number=model_number,
                ranked_causes=ranked_causes,
                safety_mandate=safety_mandate,
                citations=citations,
                follow_up_questions=follow_up_questions,
                dispatch_decision=dispatch_decision,
            ),
            "deterministic-grounded-engine",
        )

    def _build_prompt_messages(
        self,
        *,
        user_message: str,
        appliance_category: str,
        brand: str,
        model_number: str,
        ranked_causes: list[dict[str, Any]],
        safety_mandate: dict[str, Any],
        citations: list[dict[str, Any]],
        dispatch_decision: str,
    ) -> list[dict[str, str]]:
        evidence_block = "\n".join(
            f"- [{c['document_title']} p.{c['page_number']} | {c['section_title']}]: {c['snippet']}"
            for c in citations[:4]
        ) or "No direct manual clause retrieved."

        causes_block = json.dumps(
            [
                {
                    "name": rc["name"],
                    "evidence_strength": rc["evidence_strength"],
                    "confirmed_signals": rc["confirmed_signals"],
                    "safe_checks": rc["safe_checks"],
                }
                for rc in ranked_causes[:3]
            ],
            indent=2,
        )

        system = (
            "You are FieldPulse AI, a senior field-service triage and diagnostic engineer. "
            "Write a concise, grounded technical assessment based ONLY on the retrieved manual clauses and causal graph candidates below. "
            "Clearly distinguish confirmed facts from preliminary hypotheses. "
            "Never invent manual citations, page numbers, or uncalibrated probability percentages. "
            "If safety_mandate.block_diy_repair is true, instruct immediate shutoff and certified technician dispatch."
        )
        user = (
            f"Appliance: {appliance_category} | Brand: {brand} | Model: {model_number}\n"
            f"Dispatch Routing: {dispatch_decision}\n"
            f"Safety Mandate: {safety_mandate.get('mandate_text', 'Standard precautions')}\n"
            f"User Report: {user_message}\n\n"
            f"Ranked Causal Candidates:\n{causes_block}\n\n"
            f"Retrieved Manual Evidence:\n{evidence_block}"
        )
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]

    def _call_groq(self, **kwargs: Any) -> Optional[str]:
        from groq import Groq

        client = Groq(api_key=self.settings.groq_api_key, timeout=self.settings.llm_timeout_seconds)
        resp = client.chat.completions.create(
            model=self.settings.llm_model,
            messages=self._build_prompt_messages(**kwargs),
            temperature=0.15,
            max_tokens=650,
        )
        return resp.choices[0].message.content

    def _call_openai(self, **kwargs: Any) -> Optional[str]:
        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            resp = client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": self._build_prompt_messages(**kwargs),
                    "temperature": 0.15,
                    "max_tokens": 650,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def _deterministic_narrative(
        self,
        *,
        appliance_category: str,
        brand: str,
        model_number: str,
        ranked_causes: list[dict[str, Any]],
        safety_mandate: dict[str, Any],
        citations: list[dict[str, Any]],
        follow_up_questions: list[str],
        dispatch_decision: str,
    ) -> str:
        lines: list[str] = [
            f"### Triage Assessment — {brand} {appliance_category}" + (f" (`{model_number}`)" if model_number != "Unknown" else ""),
            f"**Routing Decision:** `{dispatch_decision}`",
        ]

        if safety_mandate.get("hazard_level") in ("CRITICAL", "MODERATE"):
            lines.append(f"\n> **Safety Mandate ({safety_mandate['hazard_level']}):** {safety_mandate['mandate_text']}")

        if ranked_causes:
            top = ranked_causes[0]
            lines.append(
                f"\n**Primary Suspect ({top['evidence_strength']}):** {top['name']} (*Subsystem: {top['subsystem']}*)."
            )
            if top["confirmed_signals"]:
                lines.append("- **Confirmed Signals:** " + "; ".join(top["confirmed_signals"]))
            if top["uncertain_signals"]:
                lines.append("- **Unconfirmed / Open Checks:** " + "; ".join(top["uncertain_signals"]))
            if top["safe_checks"]:
                lines.append("\n**Recommended Safe Checks:**")
                for idx, step in enumerate(top["safe_checks"], start=1):
                    lines.append(f"{idx}. {step}")
        else:
            lines.append(
                "\nInsufficient symptom specificity to isolate a single root cause from the service manual corpus."
            )

        if citations:
            lines.append("\n**Manual Provenance:**")
            for c in citations[:3]:
                lines.append(f"- *{c['document_title']}* (Page {c['page_number']} — {c['section_title']})")

        if follow_up_questions:
            lines.append("\n**Targeted Follow-Up Checks:**")
            for q in follow_up_questions[:3]:
                lines.append(f"- {q}")

        return "\n".join(lines)
