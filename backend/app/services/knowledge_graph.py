"""Causal Component-Failure Knowledge Graph powered by NetworkX."""

from dataclasses import dataclass, field
import re
from typing import Any, Optional

import networkx as nx


@dataclass(frozen=True)
class FaultSpec:
    fault_id: str
    name: str
    appliance_category: str
    subsystem: str
    error_codes: tuple[str, ...]
    symptoms: tuple[str, ...]
    keywords: tuple[str, ...]
    part_sku: str
    part_name: str
    estimated_cost_usd: float
    estimated_labor_minutes: int
    hazard_level: str
    requires_certified_tech: bool
    safe_checks: tuple[str, ...]


FAULT_CATALOG: list[FaultSpec] = [
    # Washing Machine
    FaultSpec(
        fault_id="wm_drain_pump_clog",
        name="Drain Pump Impeller Obstruction or Pump Motor Failure",
        appliance_category="Washing Machine",
        subsystem="Drainage & Pump Assembly",
        error_codes=("4E", "5E", "OE", "E18", "E24", "F21", "ND"),
        symptoms=("not draining", "standing water", "humming during drain", "slow drain", "wet clothes"),
        keywords=("drain", "pump", "filter", "coin trap", "impeller", "hose", "water left", "spin cycle"),
        part_sku="SKU-WM-DP210",
        part_name="Drain Pump Motor & Impeller Assembly",
        estimated_cost_usd=68.0,
        estimated_labor_minutes=45,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Unplug the washer and shut off water supply valves before opening the lower service flap.",
            "Drain residual water through the emergency drain tube and inspect the coin trap filter for lint, coins, or hairpins.",
            "Check the rear corrugated drain hose for kinks or standpipe blockages.",
        ),
    ),
    FaultSpec(
        fault_id="wm_door_lock_latch",
        name="Door Interlock Solenoid or Latch Switch Failure",
        appliance_category="Washing Machine",
        subsystem="Door & Safety Interlock",
        error_codes=("DE", "DE1", "DE2", "E16", "F01", "DL", "E61"),
        symptoms=("door won't lock", "won't start cycle", "clicks repeatedly", "lid switch fault"),
        keywords=("door", "latch", "lock", "interlock", "lid", "strike", "switch"),
        part_sku="SKU-WM-DL104",
        part_name="Door Lock Solenoid Switch Assembly",
        estimated_cost_usd=42.0,
        estimated_labor_minutes=35,
        hazard_level="LOW",
        requires_certified_tech=False,
        safe_checks=(
            "Verify laundry is not pinched between the door boot seal and glass.",
            "Inspect the door strike hook for cracks or misalignment.",
            "Disconnect power for 5 minutes to reset the door lock PTC thermistor before retesting.",
        ),
    ),
    FaultSpec(
        fault_id="wm_shock_bearing_suspension",
        name="Drum Suspension Damper Wear or Tub Bearing Failure",
        appliance_category="Washing Machine",
        subsystem="Drum & Suspension",
        error_codes=("UE", "UB", "DC", "E4"),
        symptoms=("loud banging", "violent vibration", "walking across floor", "roaring jet sound", "grinding noise"),
        keywords=("bang", "vibration", "shaking", "bearing", "drum", "shock", "damper", "spin", "unbalanced", "noise"),
        part_sku="SKU-WM-SB440",
        part_name="Heavy-Duty Suspension Damper & Tub Bearing Kit",
        estimated_cost_usd=115.0,
        estimated_labor_minutes=95,
        hazard_level="MODERATE",
        requires_certified_tech=True,
        safe_checks=(
            "Verify all four leveling feet sit firmly on the floor with locknuts tightened.",
            "Confirm shipping transit bolts on the rear panel were removed during installation.",
            "Run a light balanced test load; persistent roaring indicates worn tub bearings requiring teardown.",
        ),
    ),
    FaultSpec(
        fault_id="wm_inlet_water_valve",
        name="Water Inlet Solenoid Valve Failure or Mesh Screen Blockage",
        appliance_category="Washing Machine",
        subsystem="Water Intake & Fill",
        error_codes=("4C", "IE", "E17", "F20", "NF"),
        symptoms=("no water fill", "slow water fill", "leaking when off", "overfilling"),
        keywords=("fill", "inlet", "valve", "faucet", "tap", "supply", "screen", "water intake"),
        part_sku="SKU-WM-IV088",
        part_name="Dual Cold/Hot Water Inlet Solenoid Valve",
        estimated_cost_usd=49.0,
        estimated_labor_minutes=40,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Confirm hot and cold wall faucets are fully open and supply hoses are unkinked.",
            "Turn off water supply, disconnect hoses at the rear valve, and rinse sediment from the inlet mesh screens.",
        ),
    ),
    # Refrigerator
    FaultSpec(
        fault_id="ref_evaporator_defrost",
        name="Evaporator Defrost Heater or Bi-Metal Thermostat Failure",
        appliance_category="Refrigerator",
        subsystem="Defrost & Airflow",
        error_codes=("SY EF", "ER DH", "22E", "F5", "DF"),
        symptoms=("fresh food warm", "freezer cold but fridge warm", "frost buildup on back panel", "fan scraping ice"),
        keywords=("frost", "ice buildup", "defrost", "evaporator", "fridge warm", "thermostat", "heater", "airflow"),
        part_sku="SKU-RF-DF302",
        part_name="Evaporator Defrost Heater & Bi-Metal Thermostat Kit",
        estimated_cost_usd=56.0,
        estimated_labor_minutes=65,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Unplug refrigerator and inspect rear freezer panel for heavy frost or ice blocking air vents.",
            "Verify door gaskets seal cleanly all around without gaps allowing humid air infiltration.",
            "Check that fresh-food damper vent is not obstructed by food containers.",
        ),
    ),
    FaultSpec(
        fault_id="ref_condenser_fan_coil",
        name="Condenser Fan Motor Stall or Fouled Condenser Coils",
        appliance_category="Refrigerator",
        subsystem="Heat Rejection & Condenser",
        error_codes=("ER CF", "88", "E2", "CF"),
        symptoms=("both compartments warm", "compressor hot", "running continuously", "buzzing from rear"),
        keywords=("condenser", "coil", "dust", "fan", "rear", "hot sides", "warm fridge", "not cooling"),
        part_sku="SKU-RF-CF118",
        part_name="DC Condenser Cooling Fan Motor",
        estimated_cost_usd=74.0,
        estimated_labor_minutes=50,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Unplug unit and vacuum lint/dust buildup from bottom/rear condenser coils.",
            "Ensure at least 2 inches of rear ventilation clearance behind cabinet.",
        ),
    ),
    FaultSpec(
        fault_id="ref_sealed_system_compressor",
        name="Sealed Refrigerant Leak or Inverter Compressor Fault",
        appliance_category="Refrigerator",
        subsystem="Sealed Refrigerant Loop",
        error_codes=("ER CO", "3E", "F0", "PC"),
        symptoms=("not cooling at all", "compressor clicking repeatedly", "oily residue", "hissing sound"),
        keywords=("refrigerant", "freon", "r600a", "r134a", "sealed system", "compressor", "click", "relay", "not cooling"),
        part_sku="SKU-RF-SR501",
        part_name="Inverter Compressor / Sealed System Service Kit",
        estimated_cost_usd=265.0,
        estimated_labor_minutes=120,
        hazard_level="CRITICAL",
        requires_certified_tech=True,
        safe_checks=(
            "Verify temperature setpoints and ensure demo/showroom mode is disabled.",
            "Do NOT pierce or cut copper refrigerant lines; R600a is flammable and EPA-regulated.",
            "Dispatch an EPA-certified refrigeration technician for sealed-system pressure diagnostics.",
        ),
    ),
    FaultSpec(
        fault_id="ref_drain_line_clog",
        name="Defrost Drain Tube Ice or Debris Blockage",
        appliance_category="Refrigerator",
        subsystem="Condensate Drainage",
        error_codes=("DRN",),
        symptoms=("water under crisper drawers", "ice sheet on freezer floor", "water leaking onto kitchen floor"),
        keywords=("crisper", "pooling water", "drain tube", "freezer floor", "leak", "puddle"),
        part_sku="SKU-RF-DT019",
        part_name="Duckbill Drain Grommet & Heat Probe Kit",
        estimated_cost_usd=24.0,
        estimated_labor_minutes=30,
        hazard_level="LOW",
        requires_certified_tech=False,
        safe_checks=(
            "Unplug refrigerator and clear frozen debris from the defrost drain trough under the evaporator.",
            "Flush drain tube gently with warm water until flow reaches the bottom drip pan.",
        ),
    ),
    # Air Conditioner
    FaultSpec(
        fault_id="ac_capacitor_contactor",
        name="Dual-Run Capacitor or Contactor Relay Failure",
        appliance_category="Air Conditioner",
        subsystem="Outdoor Condenser Electrical",
        error_codes=("E1", "P0", "CH05", "EC5"),
        symptoms=("outdoor unit not starting", "fan won't spin", "compressor hums then trips", "tripping breaker"),
        keywords=("capacitor", "contactor", "outdoor unit", "won't start", "breaker", "hums", "fan"),
        part_sku="SKU-AC-CAP45",
        part_name="45/5 uF Dual-Run Capacitor & Contactor Kit",
        estimated_cost_usd=38.0,
        estimated_labor_minutes=40,
        hazard_level="CRITICAL",
        requires_certified_tech=True,
        safe_checks=(
            "Switch thermostat to OFF and verify main HVAC disconnect/breaker status.",
            "WARNING: Run capacitors store lethal high voltage even with power disconnected — do not touch capacitor terminals.",
            "Dispatch a licensed HVAC technician to safely discharge and test microfarad capacitance.",
        ),
    ),
    FaultSpec(
        fault_id="ac_refrigerant_low_leak",
        name="Low Refrigerant Charge or Evaporator Coil Freezing",
        appliance_category="Air Conditioner",
        subsystem="Refrigerant Circuit",
        error_codes=("E4", "EC", "F1", "P4"),
        symptoms=("blowing warm air", "frozen indoor coil", "ice on copper line", "hissing refrigerant"),
        keywords=("warm air", "ice", "frozen coil", "refrigerant", "r410a", "r32", "leak", "cooling", "pressure"),
        part_sku="SKU-AC-R410S",
        part_name="Schrader Flare Seal & EPA Refrigerant Recharge",
        estimated_cost_usd=310.0,
        estimated_labor_minutes=110,
        hazard_level="CRITICAL",
        requires_certified_tech=True,
        safe_checks=(
            "Turn cooling OFF and switch fan to ON to thaw any ice buildup on the indoor coil.",
            "Inspect return air filter for severe dust blockage before calling HVAC dispatch.",
            "Do NOT attempt to open pressurized refrigerant service ports without EPA 608 certification.",
        ),
    ),
    FaultSpec(
        fault_id="ac_condensate_drain",
        name="Condensate Drain Line Blockage or Safety Float Switch Trip",
        appliance_category="Air Conditioner",
        subsystem="Condensate Management",
        error_codes=("E5", "FL", "P1"),
        symptoms=("ac shuts off", "water dripping indoors", "overflow pan full", "musty smell"),
        keywords=("condensate", "float switch", "drip", "overflow", "water leak", "drain pan"),
        part_sku="SKU-AC-FS022",
        part_name="Condensate Overflow Safety Float Switch",
        estimated_cost_usd=29.0,
        estimated_labor_minutes=25,
        hazard_level="LOW",
        requires_certified_tech=False,
        safe_checks=(
            "Turn off system power at thermostat and inspect the indoor drain pan for standing water.",
            "Clear algae or sludge from the PVC condensate drain line using a wet/dry shop vacuum at the exterior termination.",
        ),
    ),
    FaultSpec(
        fault_id="ac_airflow_filter_blower",
        name="Restricted Air Filter or Indoor Blower Motor Fault",
        appliance_category="Air Conditioner",
        subsystem="Indoor Air Handler",
        error_codes=("E6", "H6", "CF"),
        symptoms=("weak airflow", "overheating unit", "rattling blower", "short cycling"),
        keywords=("airflow", "filter", "blower", "weak air", "overheat", "short cycle"),
        part_sku="SKU-AC-BM210",
        part_name="Variable-Speed ECM Indoor Blower Module",
        estimated_cost_usd=145.0,
        estimated_labor_minutes=75,
        hazard_level="MODERATE",
        requires_certified_tech=True,
        safe_checks=(
            "Replace or wash clogged return air filters and verify all supply registers are open.",
            "Ensure thermostat fan settings are configured properly.",
        ),
    ),
    # Dishwasher
    FaultSpec(
        fault_id="dw_drain_solenoid_clog",
        name="Dishwasher Drain Pump Impeller or Check Valve Blockage",
        appliance_category="Dishwasher",
        subsystem="Drainage & Sump",
        error_codes=("E24", "E25", "OE", "F2", "5C"),
        symptoms=("standing water in tub", "won't drain", "gurgling sink", "cycle aborts before rinse"),
        keywords=("dishwasher", "drain", "sump", "filter", "air gap", "disposal", "standing water", "check valve"),
        part_sku="SKU-DW-DP112",
        part_name="Dishwasher Drain Pump & Flapper Check Valve",
        estimated_cost_usd=62.0,
        estimated_labor_minutes=45,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Turn off dishwasher breaker before removing the cylindrical sump mesh filter.",
            "Remove glass shards, labels, or food debris from the sump well and check that the drain pump cover snaps locked.",
            "If connected to a new garbage disposal, verify the disposal knockout plug was removed.",
        ),
    ),
    FaultSpec(
        fault_id="dw_water_leak_float",
        name="Base Pan Flood Sensor Trigger or Door Seal Leak",
        appliance_category="Dishwasher",
        subsystem="Flood Protection & Seals",
        error_codes=("E15", "LC", "AE", "F1"),
        symptoms=("water on floor", "drain pump runs continuously", "tap icon flashing", "cannot turn off"),
        keywords=("e15", "flood", "base pan", "float", "leak", "gasket", "door seal", "faucet icon"),
        part_sku="SKU-DW-GS045",
        part_name="Door Perimeter Gasket & Sump O-Ring Kit",
        estimated_cost_usd=36.0,
        estimated_labor_minutes=40,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Shut off water valve under the sink and switch off the dishwasher circuit breaker.",
            "Inspect lower door seal and spray arm seams for splits causing overspray leaks.",
            "Ensure only low-suds dishwasher detergent is used; excessive suds trip base-pan flood sensors.",
        ),
    ),
    FaultSpec(
        fault_id="dw_heating_element_ntc",
        name="Circulation Heating Element or NTC Thermistor Fault",
        appliance_category="Dishwasher",
        subsystem="Heating & Thermal Control",
        error_codes=("E09", "E11", "HE", "F4"),
        symptoms=("dishes cold and wet", "detergent pod undissolved", "water never heats"),
        keywords=("heat", "cold water", "wet dishes", "drying", "thermistor", "ntc", "e09", "element"),
        part_sku="SKU-DW-HT180",
        part_name="Circulation Heat Pump & NTC Thermistor",
        estimated_cost_usd=118.0,
        estimated_labor_minutes=70,
        hazard_level="MODERATE",
        requires_certified_tech=True,
        safe_checks=(
            "Run hot water at the adjacent kitchen sink prior to starting a wash cycle.",
            "Verify rinse-aid reservoir is filled and heating element terminals are not visibly burned (with breaker OFF).",
        ),
    ),
    # Microwave
    FaultSpec(
        fault_id="mw_hv_magnetron_diode",
        name="High-Voltage Magnetron, Diode, or HV Capacitor Failure",
        appliance_category="Microwave",
        subsystem="High-Voltage RF Generation",
        error_codes=("F1", "E3", "H97", "H98"),
        symptoms=("runs without heating", "loud low buzz", "burning smell", "turntable turns but food stays cold"),
        keywords=("not heating", "cold food", "magnetron", "diode", "capacitor", "buzz", "microwave"),
        part_sku="SKU-MW-MG330",
        part_name="Magnetron Tube & High-Voltage Diode Assembly",
        estimated_cost_usd=135.0,
        estimated_labor_minutes=60,
        hazard_level="CRITICAL",
        requires_certified_tech=True,
        safe_checks=(
            "Unplug microwave immediately if burning odor or loud arcing occurs.",
            "LETHAL VOLTAGE WARNING: Do NOT open the outer microwave cabinet. High-voltage capacitors retain 2,000V–4,000V even unplugged.",
            "Route to an authorized microwave technician or evaluate unit replacement.",
        ),
    ),
    FaultSpec(
        fault_id="mw_door_microswitch",
        name="Door Interlock Monitor Switch Misalignment or Failure",
        appliance_category="Microwave",
        subsystem="Door Safety Interlock",
        error_codes=("F6", "DOOR"),
        symptoms=("trips breaker on door open", "won't start", "runs with door open", "door message"),
        keywords=("door switch", "interlock", "microswitch", "breaker", "latch", "microwave"),
        part_sku="SKU-MW-MS014",
        part_name="Triple Door Interlock Microswitch Kit",
        estimated_cost_usd=26.0,
        estimated_labor_minutes=45,
        hazard_level="CRITICAL",
        requires_certified_tech=True,
        safe_checks=(
            "Unplug unit immediately if fan/turntable operates while the door is open (RF leakage hazard).",
            "Do not open chassis due to internal high-voltage capacitor hazard; schedule certified repair.",
        ),
    ),
    FaultSpec(
        fault_id="mw_waveguide_arcing",
        name="Carbonized Mica Waveguide Cover or Food Splatter Arcing",
        appliance_category="Microwave",
        subsystem="Cavity & Waveguide",
        error_codes=("ARC",),
        symptoms=("sparks inside cavity", "flashes on right wall", "burnt cover plate"),
        keywords=("spark", "arc", "mica", "waveguide", "flash", "burnt"),
        part_sku="SKU-MW-WG008",
        part_name="Replacement Mica Waveguide Cover Plate",
        estimated_cost_usd=14.0,
        estimated_labor_minutes=15,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Stop microwave immediately and unplug from wall outlet.",
            "Inspect the interior cavity mica waveguide cover for grease carbonization or burn holes; clean cavity thoroughly.",
            "Replace burnt mica plate before resuming use; if sparks persist with clean cover, stop use immediately.",
        ),
    ),
    # Oven / Range
    FaultSpec(
        fault_id="ov_gas_igniter_leak",
        name="Gas Bake Igniter Degradation or Gas Valve / Supply Hazard",
        appliance_category="Oven",
        subsystem="Gas Ignition & Burner",
        error_codes=("F2", "F3", "E1"),
        symptoms=("smells like gas", "clicking won't light", "takes 10 minutes to ignite", "rotten egg smell"),
        keywords=("gas", "igniter", "odor", "smell", "spark", "burner", "pilot", "oven", "flame"),
        part_sku="SKU-OV-IG205",
        part_name="Silicon Carbide Gas Bake Igniter",
        estimated_cost_usd=54.0,
        estimated_labor_minutes=45,
        hazard_level="CRITICAL",
        requires_certified_tech=True,
        safe_checks=(
            "EMERGENCY PROTOCOL IF GAS ODOR IS PRESENT: Do NOT toggle light switches or appliances, evacuate area, shut off main gas valve, and contact gas utility / licensed technician.",
            "If no gas odor and purely electric glow-bar fails to light burner, shut off breaker and gas valve before technician inspection.",
        ),
    ),
    FaultSpec(
        fault_id="ov_temp_sensor_element",
        name="RTD Temperature Probe Drift or Heating Element Burnout",
        appliance_category="Oven",
        subsystem="Thermal Sensing & Heating",
        error_codes=("F30", "F31", "F10", "E2"),
        symptoms=("overheating", "uneven baking", "won't reach temperature", "visible blister on element"),
        keywords=("temperature", "overheat", "bake element", "rtd", "sensor", "probe", "broil", "cold oven"),
        part_sku="SKU-OV-TS077",
        part_name="RTD Temperature Probe & Bake Element",
        estimated_cost_usd=64.0,
        estimated_labor_minutes=40,
        hazard_level="MODERATE",
        requires_certified_tech=False,
        safe_checks=(
            "Allow oven to cool completely and turn OFF the dual-pole 240V circuit breaker.",
            "Visually inspect exposed bake/broil elements for blisters, cracks, or burnt spots.",
        ),
    ),
    FaultSpec(
        fault_id="ov_thermal_fuse_control",
        name="High-Limit Thermal Cutout Fuse Open or Control Relay Lockout",
        appliance_category="Oven",
        subsystem="Safety Cutoff & Control Board",
        error_codes=("F1", "F9", "E6", "LOC"),
        symptoms=("dead after self-clean", "display completely blank", "door locked after cycle"),
        keywords=("self-clean", "thermal fuse", "dead", "blank display", "locked door", "240v", "control board"),
        part_sku="SKU-OV-TF031",
        part_name="High-Limit Thermal Cutout Fuse",
        estimated_cost_usd=28.0,
        estimated_labor_minutes=35,
        hazard_level="MODERATE",
        requires_certified_tech=True,
        safe_checks=(
            "Verify home 240V double-pole breaker has not tripped (toggle fully OFF then ON).",
            "Never bypass a blown high-limit thermal fuse; have a qualified technician inspect cooling blower airflow.",
        ),
    ),
]


class CausalKnowledgeGraph:
    """Directed causal graph linking appliances, error codes, symptoms, faults, parts, and hazards."""

    def __init__(self) -> None:
        self.graph: nx.DiGraph = nx.DiGraph()
        self.fault_by_id: dict[str, FaultSpec] = {}
        self.error_code_index: dict[str, list[str]] = {}
        self._build_base_ontology()

    def _build_base_ontology(self) -> None:
        self.graph.clear()
        self.fault_by_id.clear()
        self.error_code_index.clear()

        for spec in FAULT_CATALOG:
            self.fault_by_id[spec.fault_id] = spec
            cat_node = f"category:{spec.appliance_category}"
            sub_node = f"subsystem:{spec.appliance_category}:{spec.subsystem}"
            fault_node = f"fault:{spec.fault_id}"
            part_node = f"part:{spec.part_sku}"
            hazard_node = f"hazard:{spec.hazard_level}"

            self.graph.add_node(cat_node, label=spec.appliance_category, node_type="ApplianceCategory")
            self.graph.add_node(sub_node, label=spec.subsystem, node_type="Subsystem")
            self.graph.add_node(
                fault_node,
                label=spec.name,
                node_type="FailureMode",
                appliance_category=spec.appliance_category,
                requires_certified_tech=spec.requires_certified_tech,
            )
            self.graph.add_node(
                part_node,
                label=f"{spec.part_sku} — {spec.part_name}",
                node_type="PartSKU",
                cost_usd=spec.estimated_cost_usd,
                labor_minutes=spec.estimated_labor_minutes,
            )
            self.graph.add_node(hazard_node, label=f"Hazard: {spec.hazard_level}", node_type="SafetyHazard")

            self.graph.add_edge(cat_node, sub_node, relation="HAS_SUBSYSTEM", weight=1.0)
            self.graph.add_edge(sub_node, fault_node, relation="EXHIBITS_FAULT", weight=1.0)
            self.graph.add_edge(fault_node, part_node, relation="REQUIRES_PART", weight=1.0)
            self.graph.add_edge(fault_node, hazard_node, relation="POSES_HAZARD", weight=1.0)

            for code in spec.error_codes:
                norm_code = code.upper().strip()
                code_node = f"code:{norm_code}"
                self.graph.add_node(code_node, label=f"Error {norm_code}", node_type="ErrorCode")
                self.graph.add_edge(code_node, fault_node, relation="INDICATES", weight=1.5)
                self.error_code_index.setdefault(norm_code, []).append(spec.fault_id)

            for sym in spec.symptoms:
                sym_node = f"symptom:{sym.lower()}"
                self.graph.add_node(sym_node, label=sym, node_type="Symptom")
                self.graph.add_edge(sym_node, fault_node, relation="SUGGESTS", weight=1.2)

    def link_manual_chunk(
        self,
        chunk_id: str,
        appliance_category: str,
        content: str,
        section_title: str = "",
    ) -> list[str]:
        """Connect an ingested manual chunk to matching fault nodes in the graph."""
        text_lower = f"{section_title} {content}".lower()
        text_upper = f"{section_title} {content}".upper()
        linked_faults: list[str] = []

        for spec in FAULT_CATALOG:
            if appliance_category != "General" and spec.appliance_category.lower() != appliance_category.lower():
                continue

            score = 0
            for code in spec.error_codes:
                if re.search(rf"\b{re.escape(code.upper())}\b", text_upper):
                    score += 3
            for kw in spec.keywords:
                if kw in text_lower:
                    score += 1

            if score >= 2:
                chunk_node = f"chunk:{chunk_id}"
                fault_node = f"fault:{spec.fault_id}"
                self.graph.add_node(chunk_node, label=section_title or chunk_id[:8], node_type="ManualClause")
                self.graph.add_edge(fault_node, chunk_node, relation="DOCUMENTED_IN", weight=float(score))
                linked_faults.append(spec.fault_id)

        return linked_faults

    def score_faults_for_query(
        self,
        query: str,
        appliance_category: Optional[str] = None,
        error_codes: Optional[list[str]] = None,
    ) -> list[dict[str, Any]]:
        """Traverse the graph from extracted error codes and symptom keywords to rank candidate faults."""
        q_lower = query.lower()
        q_codes = {c.upper().strip() for c in (error_codes or [])}

        scored: list[dict[str, Any]] = []
        for spec in FAULT_CATALOG:
            if (
                appliance_category
                and appliance_category not in ("Auto-Detect", "All", "Unknown", "")
                and spec.appliance_category.lower() != appliance_category.lower()
            ):
                continue

            score = 0.0
            confirmed: list[str] = []
            uncertain: list[str] = []

            for code in spec.error_codes:
                if code.upper() in q_codes or re.search(rf"\b{re.escape(code.upper())}\b", query.upper()):
                    score += 5.0
                    confirmed.append(f"Error code {code} matches {spec.appliance_category} fault registry")

            sym_hits = 0
            for sym in spec.symptoms:
                if sym in q_lower:
                    score += 2.5
                    sym_hits += 1
                    confirmed.append(f"Reported symptom '{sym}'")

            kw_hits = 0
            for kw in spec.keywords:
                if kw in q_lower:
                    score += 1.0
                    kw_hits += 1

            if kw_hits > 0 and sym_hits == 0:
                confirmed.append(f"Matched {kw_hits} technical component signals")

            if score <= 0:
                continue

            if not q_codes and spec.error_codes:
                uncertain.append(f"Error code unconfirmed (check display for {', '.join(spec.error_codes[:3])})")
            if kw_hits < 2:
                uncertain.append("Requires physical inspection or follow-up confirmation")

            # Add linked manual chunk IDs from graph edges
            fault_node = f"fault:{spec.fault_id}"
            linked_chunks = [
                nbr.removeprefix("chunk:")
                for nbr in self.graph.successors(fault_node)
                if nbr.startswith("chunk:")
            ]

            scored.append(
                {
                    "spec": spec,
                    "score": round(score, 3),
                    "confirmed_signals": confirmed,
                    "uncertain_signals": uncertain,
                    "linked_chunk_ids": linked_chunks,
                }
            )

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored

    def export_subgraph(
        self,
        appliance_category: Optional[str] = None,
        fault_ids: Optional[list[str]] = None,
        limit_nodes: int = 45,
    ) -> dict[str, Any]:
        """Serialize a clean subgraph for interactive visualization."""
        selected_nodes: set[str] = set()

        if fault_ids:
            for fid in fault_ids:
                fnode = f"fault:{fid}"
                if fnode in self.graph:
                    selected_nodes.add(fnode)
                    selected_nodes.update(self.graph.predecessors(fnode))
                    for nbr in self.graph.successors(fnode):
                        if not nbr.startswith("chunk:"):
                            selected_nodes.add(nbr)
        else:
            for node, data in self.graph.nodes(data=True):
                if data.get("node_type") == "ManualClause":
                    continue
                if appliance_category and appliance_category not in ("All", "Auto-Detect", ""):
                    if data.get("node_type") == "ApplianceCategory" and data.get("label") != appliance_category:
                        continue
                    if data.get("appliance_category") and data.get("appliance_category") != appliance_category:
                        continue
                selected_nodes.add(node)

        # Keep bounded for readable UI layout
        ordered_nodes = sorted(selected_nodes)[:limit_nodes]
        sub = self.graph.subgraph(ordered_nodes)

        nodes = [
            {
                "id": n,
                "label": data.get("label", n),
                "node_type": data.get("node_type", "Entity"),
            }
            for n, data in sub.nodes(data=True)
        ]
        edges = [
            {
                "source": u,
                "target": v,
                "relation": data.get("relation", "RELATED"),
                "weight": data.get("weight", 1.0),
            }
            for u, v, data in sub.edges(data=True)
        ]
        return {
            "total_graph_nodes": self.graph.number_of_nodes(),
            "total_graph_edges": self.graph.number_of_edges(),
            "nodes": nodes,
            "edges": edges,
        }
