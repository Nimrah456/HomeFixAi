"""End-to-end API integration tests covering health, auth, tickets, manuals, graph, multimodal, and analytics."""

import io
from PIL import Image


def test_health_and_analytics_endpoints(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["manuals_indexed"] >= 6
    assert body["chunks_indexed"] >= 10
    assert body["graph_nodes"] >= 50

    analytics = client.get("/api/v1/analytics/fleet")
    assert analytics.status_code == 200
    a_body = analytics.json()
    assert a_body["total_tickets"] >= 3
    assert a_body["total_manuals"] >= 6


def test_auth_register_login_and_me(client):
    import uuid
    unique_email = f"tech.{uuid.uuid4().hex[:8]}@fieldpulse.ai"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": unique_email,
            "full_name": "QA Technician",
            "password": "Password123!",
            "organization": "QA Ops",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == unique_email

    login = client.post(
        "/api/v1/auth/login",
        json={"email": unique_email, "password": "Password123!"},
    )
    assert login.status_code == 200


def test_ticket_create_multiturn_diagnose_and_status(client):
    create_res = client.post(
        "/api/v1/tickets",
        json={
            "title": "LG Refrigerator Frost & Warm Fridge",
            "appliance_category": "Refrigerator",
            "brand": "LG",
            "model_number": "LRFVS3006S",
            "initial_symptom": "Freezer is cold but fresh food section is warm.",
        },
    )
    assert create_res.status_code == 201
    ticket_id = create_res.json()["ticket"]["id"]

    turn2 = client.post(
        f"/api/v1/tickets/{ticket_id}/diagnose",
        json={"message": "Seeing heavy frost buildup on back panel and error SY EF."},
    )
    assert turn2.status_code == 200
    data = turn2.json()
    diag = data["latest_diagnosis"]
    assert "SY EF" in diag["error_codes"]
    assert diag["ranked_causes"][0]["fault_id"] == "ref_evaporator_defrost"
    assert len(diag["evidence_citations"]) >= 1

    graph_res = client.get(f"/api/v1/tickets/{ticket_id}/graph")
    assert graph_res.status_code == 200
    assert len(graph_res.json()["nodes"]) >= 3

    status_res = client.patch(f"/api/v1/tickets/{ticket_id}/status", json={"status": "resolved"})
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "resolved"


def test_manual_upload_search_and_delete(client):
    manual_text = (
        "# Custom Dryer Thermal Fault Bulletin\n"
        "Error Code: tO. Symptom: Dryer tumbles with no heat.\n"
        "Check high-limit thermostat and heating element continuity."
    ).encode("utf-8")

    up = client.post(
        "/api/v1/manuals/upload",
        data={
            "title": "Custom Dryer Bulletin",
            "appliance_category": "Dryer",
            "brand": "Maytag",
            "model_pattern": "MED*",
        },
        files={"file": ("dryer_bulletin.md", manual_text, "text/markdown")},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]
    assert up.json()["chunk_count"] >= 1

    search = client.get("/api/v1/manuals/search/clauses", params={"q": "dryer no heat high-limit thermostat"})
    assert search.status_code == 200
    assert len(search.json()["results"]) >= 1

    chunks_res = client.get(f"/api/v1/manuals/{doc_id}/chunks")
    assert chunks_res.status_code == 200
    assert len(chunks_res.json()["chunks"]) >= 1

    del_res = client.delete(f"/api/v1/manuals/{doc_id}")
    assert del_res.status_code == 204


def test_multimodal_image_upload(client):
    buf = io.BytesIO()
    img = Image.new("RGB", (120, 80), color=(245, 158, 11))
    img.save(buf, format="PNG")
    buf.seek(0)

    res = client.post(
        "/api/v1/multimodal/analyze-image",
        files={"file": ("nameplate.png", buf.read(), "image/png")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["image_metadata"]["width"] == 120
    assert body["image_metadata"]["height"] == 80
