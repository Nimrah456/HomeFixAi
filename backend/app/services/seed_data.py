"""Initializes default knowledge base manuals, sample_manual.pdf, demo account, and sample tickets."""

from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import DispatchTicket, TicketMessage, User
from app.services.diagnostic_engine import DiagnosticEngine
from app.services.ingestion import ingest_manual_bytes
from app.services.knowledge_graph import CausalKnowledgeGraph
from app.services.retrieval import HybridRetrievalEngine


BUILTIN_TECHNICAL_BULLETINS: list[dict[str, str]] = [
    {
        "title": "Front-Load Washer Service Manual — Drainage, Door Lock & Suspension",
        "appliance_category": "Washing Machine",
        "brand": "Bosch / Samsung / LG Fleet Reference",
        "model_pattern": "WA*/WF*/WM*",
        "filename": "washer_service_bulletin.md",
        "content": """# Front-Load Washer Drainage & Pump Diagnostics
Error Codes: 4E, 5E, OE, E18, E24, F21, ND.
Symptom: Washer stops mid-cycle with standing water in drum and emits a low humming sound during drain phase.
Root Cause: Drain pump impeller jammed by coins, hairpins, or lint in the coin trap filter, or kinked corrugated rear drain hose.
Procedure: Unplug power cord and close water taps. Open lower service access flap, drain residual water via emergency drain tube, unscrew pump trap counter-clockwise, clear debris, and inspect impeller blades for free rotation. Replace SKU-WM-DP210 if motor winding resistance is open.

## Door Interlock Solenoid & Latch Assembly
Error Codes: DE, DE1, DE2, E16, F01, DL.
Symptom: Cycle fails to start and door lock clicks repeatedly without latching.
Root Cause: Door strike misalignment, pinched door boot gasket, or failed PTC door interlock switch (SKU-WM-DL104).
Procedure: Inspect door strike hook and boot seal. Reset power for 5 minutes to allow thermal lock bimetal to cool.

## Tub Suspension Dampers & Drum Bearings
Error Codes: UE, UB, DC.
Symptom: Violent vibration, loud banging during high-speed spin, or roaring jet-engine noise when turning drum by hand.
Root Cause: Worn hydraulic shock dampers or corroded rear tub bearing seal (SKU-WM-SB440). Verify shipping transit bolts were removed and leveling feet are locked.

## Water Inlet Solenoid Valve & Mesh Screens
Error Codes: 4C, IE, E17, F20.
Symptom: Slow water fill, no water entering detergent dispenser, or continuous trickle when powered off.
Procedure: Shut off taps, unscrew supply hoses, rinse inlet sediment mesh screens, or replace dual inlet solenoid valve (SKU-WM-IV088).
""",
    },
    {
        "title": "Refrigerator & Freezer Sealed System, Defrost & Airflow Manual",
        "appliance_category": "Refrigerator",
        "brand": "Whirlpool / LG / Samsung Fleet Reference",
        "model_pattern": "RF*/LRF*/WRF*",
        "filename": "refrigerator_service_bulletin.md",
        "content": """# Evaporator Defrost Heater & Bi-Metal Thermostat
Error Codes: SY EF, ER DH, 22E, F5.
Symptom: Freezer stays below freezing while fresh food compartment warms above 48F; heavy frost buildup coats the rear freezer panel and evaporator fan blades scrape ice.
Root Cause: Open defrost heater element or failed bi-metal defrost thermostat (SKU-RF-DF302) preventing automatic melt cycles and blocking cold air return damper.
Safety Warning: Unplug refrigerator before removing rear freezer evaporator cover.

## Condenser Fan Motor & Fouled Coils
Error Codes: ER CF, 88, E2.
Symptom: Both refrigerator and freezer compartments warm up, cabinet divider feels very hot, compressor runs continuously.
Root Cause: Dust-fouled condenser coils or stalled DC condenser fan motor (SKU-RF-CF118). Vacuum coils and confirm fan blade spins freely.

## Sealed Refrigerant Loop & Inverter Compressor
Error Codes: ER CO, 3E, F0.
Symptom: Unit fails to cool at all, compressor clicks every 3 to 5 minutes, oily residue or hissing near copper tubing.
Safety Mandate: R600a isobutane refrigerant is flammable and sealed systems require EPA Section 608 recovery equipment. Do NOT pierce copper lines. Dispatch certified refrigeration technician (SKU-RF-SR501).

## Defrost Drain Tube Blockage
Symptom: Water pooling beneath crisper drawers or sheet of ice across freezer floor.
Procedure: Unplug unit, thaw ice plug in defrost drain trough under evaporator, and flush drain line with warm water; install drain heat probe/grommet (SKU-RF-DT019).
""",
    },
    {
        "title": "Split & Central HVAC Air Conditioner Field Diagnostic Guide",
        "appliance_category": "Air Conditioner",
        "brand": "Carrier / Daikin / Trane Fleet Reference",
        "model_pattern": "AC*/DX*/XR*",
        "filename": "hvac_ac_service_bulletin.md",
        "content": """# Outdoor Condenser Dual-Run Capacitor & Contactor
Error Codes: E1, P0, CH05.
Symptom: Indoor thermostat calls for cooling, outdoor condenser fan does not spin, compressor hums briefly and trips breaker.
Critical Safety Mandate: Dual-run capacitors store lethal high-voltage electrical energy even when the disconnect breaker is OFF. Do not touch capacitor terminals. Dispatch licensed HVAC technician to test microfarads and replace 45/5 uF capacitor (SKU-AC-CAP45).

## Low Refrigerant Charge & Evaporator Coil Icing
Error Codes: E4, EC, F1, P4.
Symptom: Supply vents blow warm air, indoor evaporator coil is encased in ice, frost forms on insulated copper suction line.
Root Cause: Low R410A or R32 refrigerant charge from flare or coil pinhole leak (SKU-AC-R410S), or severely restricted return airflow. Turn cooling OFF and fan ON to thaw coil; EPA-certified technician required for refrigerant pressure testing and recharge.

## Condensate Drain Line & Overflow Safety Float Switch
Error Codes: E5, FL, P1.
Symptom: Air conditioner shuts off unexpectedly and water drips from indoor air handler pan.
Procedure: Inspect condensate drain pan for standing water tripping float switch (SKU-AC-FS022). Vacuum clear algae clog from exterior PVC condensate line.

## Indoor Blower Airflow & ECM Motor
Error Codes: E6, H6.
Symptom: Weak supply airflow, indoor unit short cycling, or blower motor rattling (SKU-AC-BM210). Replace clogged air filter first.
""",
    },
    {
        "title": "Dishwasher Sump Drainage, Flood Protection & Heating Service Manual",
        "appliance_category": "Dishwasher",
        "brand": "Bosch / KitchenAid / Miele Fleet Reference",
        "model_pattern": "SHX*/KD*/G*",
        "filename": "dishwasher_service_bulletin.md",
        "content": """# Dishwasher Drainage & Sump Check Valve
Error Codes: E24, E25, OE, F2, 5C.
Symptom: Standing dirty water remains at bottom of tub after cycle, sink gurgles, or wash aborts before rinse.
Root Cause: Blocked sump mesh filter, jammed drain pump impeller, missing check valve flapper, or garbage disposal knockout plug not removed on new installs (SKU-DW-DP112).
Procedure: Switch off dishwasher breaker, twist out cylindrical sump filter, clear glass/food debris, verify drain pump impeller cover clicks firmly back into place.

## Base Pan Flood Sensor & Door Seal Leak
Error Codes: E15, LC, AE, F1.
Symptom: Water on kitchen floor, faucet icon flashes, drain pump runs continuously even with door open.
Root Cause: Water accumulated in lower base pan activating Styrofoam flood float switch due to split lower door gasket (SKU-DW-GS045) or excessive detergent suds. Shut off water supply valve and breaker before inspecting seals.

## Circulation Heat Pump & NTC Thermistor
Error Codes: E09, E11, HE, F4.
Symptom: Dishes remain cold and wet after cycle, detergent pod fails to dissolve cleanly.
Root Cause: Open heating element ring inside circulation heat pump or drifted NTC temperature sensor (SKU-DW-HT180). Requires multimeter continuity check with 120V breaker off.
""",
    },
    {
        "title": "Microwave Oven High-Voltage Safety, Interlock & Waveguide Guide",
        "appliance_category": "Microwave",
        "brand": "Panasonic / Whirlpool / LG Fleet Reference",
        "model_pattern": "NN*/WMH*/LMC*",
        "filename": "microwave_service_bulletin.md",
        "content": """# High-Voltage Magnetron, Diode & Capacitor Safety
Error Codes: F1, E3, H97, H98.
Symptom: Microwave turntable rotates and light turns on, but food stays completely cold, often accompanied by a loud low-frequency hum or electrical burning odor.
Critical Safety Mandate: Microwave ovens contain a high-voltage capacitor rated at 2,000V to 4,000V that retains lethal charge even when unplugged. NEVER remove the outer cabinet cover for DIY testing. Dispatch authorized technician for magnetron/HV diode service (SKU-MW-MG330).

## Door Interlock Monitor Microswitch
Error Codes: F6, DOOR.
Symptom: House circuit breaker trips immediately when opening or closing door, or unit runs with door unlatched.
Safety Mandate: Immediate unplug required to prevent microwave RF exposure. Certified repair required to align and replace triple door interlock switches (SKU-MW-MS014).

## Cavity Arcing & Carbonized Waveguide Cover
Symptom: Bright sparks or arcing flashes on interior side wall during heating.
Procedure: Unplug microwave immediately. Inspect mica waveguide cover plate for grease carbonization or burn pits. Clean interior splatter and replace damaged mica plate (SKU-MW-WG008).
""",
    },
    {
        "title": "Gas & Electric Oven / Range Ignition, Thermal Sensor & Cutoff Manual",
        "appliance_category": "Oven",
        "brand": "GE / Whirlpool / Frigidaire Fleet Reference",
        "model_pattern": "JGB*/WFE*/FGG*",
        "filename": "oven_service_bulletin.md",
        "content": """# Gas Bake Igniter & Gas Supply Emergency Protocol
Error Codes: F2, F3, E1.
Symptom: Strong gas odor or rotten egg smell, igniter clicks continuously without lighting, or bake burner takes more than 90 seconds to ignite.
Emergency Safety Mandate: If gas odor is present, do NOT operate light switches or appliances, evacuate immediately, shut off main gas supply valve, and call gas utility or licensed technician. For weak glow-bar igniter with no gas leak, replace silicon carbide bake igniter (SKU-OV-IG205).

## RTD Temperature Probe & Bake Element
Error Codes: F30, F31, F10, E2.
Symptom: Oven overheats, burns food unevenly, or fails to reach setpoint; visible blister or split on lower bake element.
Procedure: Allow cavity to cool and switch OFF dual-pole 240V breaker. Measure RTD probe resistance (~1080 ohms at room temp) and inspect bake element (SKU-OV-TS077).

## High-Limit Thermal Cutout Fuse
Error Codes: F1, F9, E6, LOC.
Symptom: Oven display goes completely dead and door remains locked immediately after running a high-temperature self-clean cycle.
Root Cause: Tripped high-limit thermal cutout fuse (SKU-OV-TF031) protecting wiring harness. Verify 240V breaker and dispatch technician to inspect cooling fan airflow.
""",
    },
]


def seed_database_and_index(
    db: Session,
    graph: CausalKnowledgeGraph,
    retriever: HybridRetrievalEngine,
    engine: DiagnosticEngine,
) -> None:
    """Ensure built-in manuals, sample_manual.pdf, demo user, and sample tickets exist."""
    settings = get_settings()

    # 1. Demo fleet dispatcher account
    demo_email = "dispatcher@fieldpulse.ai"
    demo_user = db.query(User).filter(User.email == demo_email).first()
    if not demo_user:
        demo_user = User(
            email=demo_email,
            full_name="Alex Mercer (Lead Dispatcher)",
            organization="FieldPulse Metro Service Fleet",
            role="admin",
            hashed_password=hash_password("FieldPulse2026!"),
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

    # 2. Ingest built-in multi-appliance service bulletins
    for item in BUILTIN_TECHNICAL_BULLETINS:
        ingest_manual_bytes(
            db,
            graph,
            title=item["title"],
            filename=item["filename"],
            content_bytes=item["content"].encode("utf-8"),
            appliance_category=item["appliance_category"],
            brand=item["brand"],
            model_pattern=item["model_pattern"],
            source_license="FieldPulse Synthetic OEM Reference Corpus",
            uploaded_by=demo_user.id,
        )

    # 3. Ingest legacy repository sample_manual.pdf if available
    sample_pdf_path = Path(settings.manuals_dir) / "sample_manual.pdf"
    if sample_pdf_path.exists():
        pdf_bytes = sample_pdf_path.read_bytes()
        ingest_manual_bytes(
            db,
            graph,
            title="Bosch Washing Machine User & Installation Manual (Repo Asset)",
            filename="sample_manual.pdf",
            content_bytes=pdf_bytes,
            appliance_category="Washing Machine",
            brand="Bosch",
            model_pattern="WAN*/WAJ*",
            source_license="Original HomeFixAi Repository Manual",
            uploaded_by=demo_user.id,
        )

    # 4. Build retrieval index across all indexed chunks
    retriever.rebuild(db)

    # 5. Seed 3 realistic sample dispatch tickets if database has none
    if db.query(DispatchTicket).count() == 0:
        sample_tickets = [
            (
                "Bosch Dishwasher E24 Standing Water",
                "Dishwasher",
                "Bosch",
                "SHXM63W55N",
                "Dishwasher stopped mid-cycle with standing water in the sump and code E24 flashing.",
                "in_progress",
            ),
            (
                "Carrier Split AC Frozen Coil & E4 Alert",
                "Air Conditioner",
                "Carrier",
                "CA16NA036",
                "Air conditioner is blowing warm air, indoor coil is iced up, and thermostat displays E4.",
                "dispatched",
            ),
            (
                "Samsung Washer 4E Not Draining",
                "Washing Machine",
                "Samsung",
                "WF45R6100AW",
                "Front-load washer humming during spin, not draining water, showing error 4E.",
                "open",
            ),
        ]
        for title, cat, brand, model, symptom, status_val in sample_tickets:
            diag = engine.diagnose(
                user_message=symptom,
                appliance_category=cat,
                brand=brand,
                model_number=model,
            )
            ticket = DispatchTicket(
                user_id=demo_user.id,
                title=title,
                appliance_category=diag.appliance_category,
                brand=diag.brand,
                model_number=diag.model_number,
                error_codes_json=diag.error_codes,
                status=status_val,
                severity=diag.severity,
                dispatch_decision=diag.dispatch_decision,
                primary_cause=diag.ranked_causes[0].name if diag.ranked_causes else None,
                evidence_strength=diag.ranked_causes[0].evidence_strength if diag.ranked_causes else "Pending",
                hazard_level=diag.safety_mandate.hazard_level,
                estimated_cost_usd=diag.estimated_total_cost_usd,
                estimated_minutes=diag.estimated_repair_minutes,
            )
            db.add(ticket)
            db.flush()

            db.add(TicketMessage(ticket_id=ticket.id, role="user", content=symptom))
            db.add(
                TicketMessage(
                    ticket_id=ticket.id,
                    role="assistant",
                    content=diag.narrative_summary,
                    structured_payload_json=diag.model_dump(),
                    latency_ms=diag.latency_ms,
                )
            )
            db.commit()
