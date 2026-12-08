"""Tests for Hybrid Retrieval (Dense + BM25 + Graph + RRF + Reranking) and Diagnostic Engine."""

from app.services.diagnostic_engine import DiagnosticEngine
from app.services.knowledge_graph import CausalKnowledgeGraph
from app.services.llm_client import LLMService


def test_diagnostic_engine_safety_mandate_for_gas_and_microwave():
    kg = CausalKnowledgeGraph()

    class EmptyRetriever:
        def search(self, **_kwargs):
            return []

    engine = DiagnosticEngine(graph=kg, retriever=EmptyRetriever(), llm_service=LLMService())

    gas_diag = engine.diagnose(
        user_message="Strong gas smell near GE oven and burner clicks without igniting.",
        appliance_category="Oven",
        brand="GE",
    )
    assert gas_diag.safety_mandate.hazard_level == "CRITICAL"
    assert gas_diag.safety_mandate.block_diy_repair is True
    assert gas_diag.dispatch_decision == "EMERGENCY_SHUTOFF"
    assert gas_diag.severity == "P1"

    mw_diag = engine.diagnose(
        user_message="Panasonic microwave turns on and spins but food stays cold with loud buzz.",
        appliance_category="Microwave",
        brand="Panasonic",
    )
    assert mw_diag.safety_mandate.hazard_level == "CRITICAL"
    assert mw_diag.safety_mandate.block_diy_repair is True
    assert mw_diag.dispatch_decision == "DISPATCH_CERTIFIED_TECH"
    assert mw_diag.ranked_causes[0].fault_id == "mw_hv_magnetron_diode"


def test_diagnostic_engine_multi_turn_entity_accumulation():
    kg = CausalKnowledgeGraph()

    class EmptyRetriever:
        def search(self, **_kwargs):
            return []

    engine = DiagnosticEngine(graph=kg, retriever=EmptyRetriever(), llm_service=LLMService())
    diag = engine.diagnose(
        user_message="Now it is showing error code E24.",
        history_messages=["My Bosch dishwasher has standing water in the tub."],
    )
    assert diag.appliance_category == "Dishwasher"
    assert diag.brand == "Bosch"
    assert "E24" in diag.error_codes
    assert diag.ranked_causes[0].fault_id == "dw_drain_solenoid_clog"
    assert diag.recommended_parts[0].sku == "SKU-DW-DP112"
