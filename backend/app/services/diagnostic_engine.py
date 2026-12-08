"""Six-stage Agentic Triage, Causal Fault Inference & Dispatch Routing Engine."""

import re
import time
from typing import Any, Optional

from app.schemas.tickets import (
    EvidenceCitation,
    RankedCause,
    RecommendedPart,
    SafetyMandate,
    StructuredDiagnosis,
    TriageTraceStep,
)
from app.services.ingestion import ERROR_CODE_PATTERN, detect_appliance_category
from app.services.knowledge_graph import CausalKnowledgeGraph, FAULT_CATALOG
from app.services.llm_client import LLMService
from app.services.retrieval import HybridRetrievalEngine


KNOWN_BRANDS = (
    "Bosch",
    "Samsung",
    "LG",
    "Whirlpool",
    "GE",
    "Frigidaire",
    "Maytag",
    "KitchenAid",
    "Miele",
    "Electrolux",
    "Carrier",
    "Trane",
    "Daikin",
    "Panasonic",
)

MODEL_PATTERN = re.compile(r"\b[A-Z]{2,5}[0-9]{2,}[A-Z0-9-]{1,8}\b")

SYMPTOM_LEXICON = (
    "not draining",
    "won't drain",
    "standing water",
    "not cooling",
    "blowing warm air",
    "frost buildup",
    "ice buildup",
    "water leak",
    "water on floor",
    "dripping",
    "loud banging",
    "vibration",
    "shaking",
    "grinding noise",
    "humming",
    "clicking",
    "won't start",
    "tripping breaker",
    "not heating",
    "cold dishes",
    "sparks",
    "arcing",
    "burning smell",
    "gas smell",
    "overheating",
    "blank display",
    "door won't lock",
)


class DiagnosticEngine:
    """Orchestrates entity extraction, safety gating, hybrid retrieval, causal inference, and dispatch routing."""

    def __init__(
        self,
        graph: CausalKnowledgeGraph,
        retriever: HybridRetrievalEngine,
        llm_service: LLMService,
    ) -> None:
        self.graph = graph
        self.retriever = retriever
        self.llm = llm_service

    def extract_entities(
        self,
        combined_text: str,
        hint_category: Optional[str] = None,
        hint_brand: Optional[str] = None,
        hint_model: Optional[str] = None,
    ) -> dict[str, Any]:
        brand = hint_brand if hint_brand and hint_brand not in ("Unknown", "") else "Unknown"
        if brand == "Unknown":
            for b in KNOWN_BRANDS:
                if re.search(rf"\b{re.escape(b)}\b", combined_text, re.I):
                    brand = b
                    break

        model_number = hint_model if hint_model and hint_model not in ("Unknown", "") else "Unknown"
        if model_number == "Unknown":
            model_matches = [
                m for m in MODEL_PATTERN.findall(combined_text.upper()) if not m.startswith("SKU-")
            ]
            if model_matches:
                model_number = model_matches[0]

        error_codes = sorted(set(ERROR_CODE_PATTERN.findall(combined_text.upper())))
        # Filter out model number fragments or trivial 2-char words accidentally captured
        valid_codes = [c for c in error_codes if c != model_number and c not in ("NO", "ON", "OF", "IN", "TO", "AC")]

        category = (
            hint_category
            if hint_category and hint_category not in ("Auto-Detect", "Unknown", "")
            else detect_appliance_category(combined_text, fallback="General")
        )

        # Fallback: infer category from unique error code if text lacked appliance name
        if category == "General" and valid_codes:
            for code in valid_codes:
                fault_ids = self.graph.error_code_index.get(code, [])
                if fault_ids:
                    category = self.graph.fault_by_id[fault_ids[0]].appliance_category
                    break

        lower = combined_text.lower()
        symptoms = [s for s in SYMPTOM_LEXICON if s in lower]
        if not symptoms and valid_codes:
            symptoms = [f"error code {c} displayed" for c in valid_codes]

        return {
            "appliance_category": category,
            "brand": brand,
            "model_number": model_number,
            "error_codes": valid_codes,
            "symptoms": symptoms,
        }

    def evaluate_safety(
        self,
        combined_text: str,
        appliance_category: str,
        ranked_faults: list[dict[str, Any]],
    ) -> SafetyMandate:
        lower = combined_text.lower()
        hazards: list[str] = []
        block_diy = False
        level = "LOW"

        if any(term in lower for term in ("gas smell", "rotten egg", "gas leak", "hissing gas")):
            hazards.append("Combustible Gas Leak / Ignition Hazard")
            level = "CRITICAL"
            block_diy = True

        if any(term in lower for term in ("spark", "arcing", "burning smell", "smells burnt", "burnt", "smoke", "shock", "exposed wire")):
            hazards.append("Electrical Arcing / Fire / Shock Hazard")
            level = "CRITICAL"
            block_diy = True

        if appliance_category == "Microwave" and any(
            term in lower for term in ("not heating", "without heating", "stays cold", "buzz", "door", "breaker", "magnetron", "capacitor")
        ):
            hazards.append("Lethal High-Voltage Magnetron/Capacitor Enclosure (2,000V–4,000V)")
            level = "CRITICAL"
            block_diy = True

        if any(term in lower for term in ("refrigerant", "freon", "r410a", "r600a", "sealed system", "oily residue")):
            hazards.append("Pressurized / Flammable Refrigerant Circuit (EPA 608 Required)")
            level = "CRITICAL"
            block_diy = True

        if any(term in lower for term in ("capacitor", "contactor", "240v")):
            hazards.append("High-Voltage Capacitor / 240V Mains Hazard")
            level = "CRITICAL"
            block_diy = True

        if not hazards and (
            any(term in lower for term in ("leak", "standing water", "flood", "breaker", "power", "water"))
            or any(f["spec"].hazard_level == "MODERATE" for f in ranked_faults[:1])
        ):
            hazards.append("Water & Mains Power Proximity Hazard")
            level = "MODERATE"

        if level == "CRITICAL":
            mandate_text = (
                "CRITICAL SAFETY MANDATE: Immediately disconnect electrical power (and shut off gas/water mains if applicable). "
                "Do NOT open sealed refrigerant lines, microwave HV enclosures, or capacitor compartments. Dispatch a certified technician."
            )
        elif level == "MODERATE":
            mandate_text = (
                "CAUTION: Unplug the appliance or switch off its dedicated circuit breaker and close water supply valves "
                "before performing visual filter, hose, or gasket checks."
            )
        else:
            mandate_text = "Standard lockout precaution: verify power is switched off before physical inspection."

        return SafetyMandate(
            hazard_level=level,
            hazards_detected=hazards,
            mandate_text=mandate_text,
            block_diy_repair=block_diy,
        )

    def _evidence_strength_label(self, score: float) -> str:
        if score >= 5.5:
            return "Strong Evidence"
        if score >= 2.5:
            return "Moderate Evidence"
        return "Preliminary Hypothesis"

    def _generate_follow_ups(
        self,
        combined_text: str,
        entities: dict[str, Any],
        ranked_causes: list[RankedCause],
    ) -> list[str]:
        lower = combined_text.lower()
        questions: list[str] = []

        if not entities["error_codes"]:
            questions.append("Does the control panel display any blinking LED pattern or alphanumeric error code?")
        if entities["brand"] == "Unknown":
            questions.append("What is the appliance brand and model number from the door-frame or rear rating sticker?")

        category = entities["appliance_category"]
        if category in ("Washing Machine", "Dishwasher") and "filter" not in lower and "coin trap" not in lower:
            questions.append("Have you inspected the lower pump/sump filter for coins, lint, or debris?")
        elif category == "Refrigerator" and "frost" not in lower and "coil" not in lower:
            questions.append("Is frost visible on the rear freezer panel, and is the condenser fan spinning?")
        elif category == "Air Conditioner" and "ice" not in lower and "filter" not in lower:
            questions.append("Is there ice on the indoor coil/copper suction line, and is the outdoor fan running?")
        elif category == "Oven" and "gas" not in lower and "electric" not in lower:
            questions.append("Is this a gas or 240V electric unit, and do any burner elements glow or click?")
        elif category == "Microwave" and "spark" not in lower:
            questions.append("Does the turntable spin and interior light turn on without heating, or do you hear a loud buzz?")

        if not ranked_causes:
            questions.append("When did the fault start, and does it occur immediately on startup or mid-cycle?")

        return questions[:3]

    def diagnose(
        self,
        *,
        user_message: str,
        history_messages: list[str] | None = None,
        retrieval_mode: str = "fieldpulse_full",
        appliance_category: Optional[str] = None,
        brand: Optional[str] = None,
        model_number: Optional[str] = None,
        image_analysis_context: Optional[str] = None,
    ) -> StructuredDiagnosis:
        overall_start = time.perf_counter()
        trace: list[TriageTraceStep] = []

        context_parts = list(history_messages or []) + [user_message]
        if image_analysis_context:
            context_parts.append(image_analysis_context)
        combined_text = "\n".join(p for p in context_parts if p)

        # Stage 1: Entity & Symptom Extraction
        t0 = time.perf_counter()
        entities = self.extract_entities(
            combined_text,
            hint_category=appliance_category,
            hint_brand=brand,
            hint_model=model_number,
        )
        trace.append(
            TriageTraceStep(
                stage="Entity & Symptom Extraction",
                status="completed",
                summary=(
                    f"Category={entities['appliance_category']}, Brand={entities['brand']}, "
                    f"Codes={entities['error_codes'] or ['None']}, Symptoms={len(entities['symptoms'])}"
                ),
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
            )
        )

        # Stage 2: Causal Knowledge Graph Traversal
        t1 = time.perf_counter()
        graph_faults = self.graph.score_faults_for_query(
            query=combined_text,
            appliance_category=entities["appliance_category"],
            error_codes=entities["error_codes"],
        )
        trace.append(
            TriageTraceStep(
                stage="Causal Knowledge Graph Traversal",
                status="completed",
                summary=f"Evaluated {len(FAULT_CATALOG)} causal fault nodes; matched {len(graph_faults)} candidates.",
                duration_ms=round((time.perf_counter() - t1) * 1000, 2),
            )
        )

        # Stage 3: Safety & Hazard Gatekeeper
        t2 = time.perf_counter()
        safety_mandate = self.evaluate_safety(
            combined_text=combined_text,
            appliance_category=entities["appliance_category"],
            ranked_faults=graph_faults,
        )
        trace.append(
            TriageTraceStep(
                stage="Safety & Hazard Gatekeeper",
                status="flagged" if safety_mandate.hazard_level == "CRITICAL" else "completed",
                summary=f"Hazard={safety_mandate.hazard_level}; block_diy={safety_mandate.block_diy_repair}",
                duration_ms=round((time.perf_counter() - t2) * 1000, 2),
            )
        )

        # Stage 4: Hybrid RAG Retrieval & Reranking
        t3 = time.perf_counter()
        retrieved = self.retriever.search(
            query=combined_text,
            mode=retrieval_mode,
            top_k=5,
            appliance_category=entities["appliance_category"],
            brand=entities["brand"],
            error_codes=entities["error_codes"],
        )
        citations = [
            EvidenceCitation(
                chunk_id=cand.chunk.chunk_id,
                document_id=cand.chunk.document_id,
                document_title=cand.chunk.document_title,
                appliance_category=cand.chunk.appliance_category,
                brand=cand.chunk.brand,
                page_number=cand.chunk.page_number,
                section_title=cand.chunk.section_title,
                snippet=cand.chunk.content[:340].strip(),
                retrieval_score=cand.score,
                retrieval_channels=cand.channels,
            )
            for cand in retrieved
        ]
        trace.append(
            TriageTraceStep(
                stage=f"Hybrid Retrieval ({retrieval_mode})",
                status="completed",
                summary=f"Retrieved {len(citations)} grounded manual clauses across {len({c.document_id for c in citations})} document(s).",
                duration_ms=round((time.perf_counter() - t3) * 1000, 2),
            )
        )

        # Stage 5: Fault Ranking, Parts Prediction & Dispatch Routing
        t4 = time.perf_counter()
        ranked_causes: list[RankedCause] = []
        recommended_parts: list[RecommendedPart] = []

        for item in graph_faults[:3]:
            spec = item["spec"]
            # Boost support score if retrieved chunks directly corroborate the fault keywords/error codes
            corroborating_chunks = sum(
                1
                for c in citations
                if c.appliance_category == spec.appliance_category
                and (
                    any(code in c.snippet.upper() for code in spec.error_codes)
                    or any(kw in c.snippet.lower() for kw in spec.keywords[:4])
                )
            )
            combined_score = round(item["score"] + corroborating_chunks * 0.75, 2)
            confirmed = list(item["confirmed_signals"])
            if corroborating_chunks > 0:
                confirmed.append(f"Corroborated by {corroborating_chunks} retrieved manual clause(s)")

            ranked_causes.append(
                RankedCause(
                    fault_id=spec.fault_id,
                    name=spec.name,
                    subsystem=spec.subsystem,
                    evidence_strength=self._evidence_strength_label(combined_score),
                    support_score=combined_score,
                    confirmed_signals=confirmed,
                    uncertain_signals=item["uncertain_signals"],
                    evidence_summary=f"Subsystem '{spec.subsystem}' matched via causal graph and manual clauses.",
                    safe_checks=list(spec.safe_checks),
                    requires_certified_tech=spec.requires_certified_tech or safety_mandate.block_diy_repair,
                )
            )
            recommended_parts.append(
                RecommendedPart(
                    sku=spec.part_sku,
                    name=spec.part_name,
                    estimated_cost_usd=spec.estimated_cost_usd,
                    estimated_labor_minutes=spec.estimated_labor_minutes,
                    related_fault=spec.name,
                )
            )

        follow_ups = self._generate_follow_ups(combined_text, entities, ranked_causes)

        if safety_mandate.hazard_level == "CRITICAL" and any(
            term in combined_text.lower()
            for term in ("gas smell", "rotten egg", "smoke", "sparks", "arcing", "burning smell", "smells burnt")
        ):
            dispatch_decision = "EMERGENCY_SHUTOFF"
            severity = "P1"
            rationale = "Active gas/electrical/thermal safety hazard detected; immediate utility shutoff and technician dispatch required."
        elif safety_mandate.block_diy_repair or (ranked_causes and ranked_causes[0].requires_certified_tech):
            dispatch_decision = "DISPATCH_CERTIFIED_TECH"
            severity = "P2"
            rationale = "Primary fault involves sealed refrigerant, high-voltage components, gas ignition, or structural disassembly."
        elif ranked_causes and ranked_causes[0].support_score >= 3.0:
            dispatch_decision = "PARTS_AND_DIY_GUIDED"
            severity = "P3"
            rationale = "Low-risk serviceable fault identified with supporting manual clauses and safe inspection steps."
        else:
            dispatch_decision = "NEEDS_CLARIFICATION"
            severity = "P4"
            rationale = "Symptom report requires targeted follow-up answers before committing truck roll or parts order."

        est_cost = recommended_parts[0].estimated_cost_usd if recommended_parts else 0.0
        est_minutes = recommended_parts[0].estimated_labor_minutes if recommended_parts else 0

        trace.append(
            TriageTraceStep(
                stage="Causal Ranking & Dispatch Router",
                status="completed",
                summary=f"Decision={dispatch_decision}, Severity={severity}, TopParts={len(recommended_parts)}",
                duration_ms=round((time.perf_counter() - t4) * 1000, 2),
            )
        )

        # Stage 6: Grounded Narrative Synthesis
        t5 = time.perf_counter()
        narrative, provider_used = self.llm.generate_grounded_narrative(
            user_message=user_message,
            appliance_category=entities["appliance_category"],
            brand=entities["brand"],
            model_number=entities["model_number"],
            ranked_causes=[rc.model_dump() for rc in ranked_causes],
            safety_mandate=safety_mandate.model_dump(),
            citations=[c.model_dump() for c in citations],
            follow_up_questions=follow_ups,
            dispatch_decision=dispatch_decision,
        )
        trace.append(
            TriageTraceStep(
                stage="Grounded Synthesis",
                status="completed",
                summary=f"Synthesized structured narrative via {provider_used}.",
                duration_ms=round((time.perf_counter() - t5) * 1000, 2),
            )
        )

        total_latency_ms = round((time.perf_counter() - overall_start) * 1000, 2)

        return StructuredDiagnosis(
            appliance_category=entities["appliance_category"],
            brand=entities["brand"],
            model_number=entities["model_number"],
            error_codes=entities["error_codes"],
            extracted_symptoms=entities["symptoms"],
            severity=severity,
            dispatch_decision=dispatch_decision,
            dispatch_rationale=rationale,
            safety_mandate=safety_mandate,
            ranked_causes=ranked_causes,
            recommended_parts=recommended_parts,
            estimated_total_cost_usd=est_cost,
            estimated_repair_minutes=est_minutes,
            follow_up_questions=follow_ups,
            evidence_citations=citations,
            triage_trace=trace,
            narrative_summary=narrative,
            llm_provider_used=provider_used,
            retrieval_mode=retrieval_mode,
            latency_ms=total_latency_ms,
        )
