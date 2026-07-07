import time

from fastapi.testclient import TestClient

from app.main import app

CHANGE = {
    "title": "Introduce usage-based billing",
    "description": (
        "Customers should be billed based on monthly usage. Update invoice "
        "generation, expose usage data in the customer portal, and feed "
        "analytics reporting for finance."
    ),
    "priority": "high",
}


def test_health_reports_component_modes() -> None:
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert set(body["components"]) == {"llm_provider", "mcp_mode", "checkpointer", "run_store"}


def test_synchronous_analysis_returns_delivery_plan() -> None:
    with TestClient(app) as client:
        response = client.post("/api/v1/change-requests/analyze", json=CHANGE)
        assert response.status_code == 200
        plan = response.json()
        assert plan["requirements"] and plan["impacted_systems"]
        assert plan["tasks"] and plan["tickets"]

        run_id = plan["run_id"]
        record = client.get(f"/api/v1/runs/{run_id}").json()
        assert record["status"] == "completed"


def test_async_submission_and_polling() -> None:
    with TestClient(app) as client:
        response = client.post("/api/v1/change-requests", json=CHANGE)
        assert response.status_code == 202
        run_id = response.json()["run_id"]

        for _ in range(100):
            record = client.get(f"/api/v1/runs/{run_id}").json()
            if record["status"] in ("completed", "failed"):
                break
            time.sleep(0.05)
        assert record["status"] == "completed"
        assert record["plan"]["tickets"]


def test_validation_rejects_short_description() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/change-requests/analyze",
            json={"title": "ok", "description": "short"},
        )
        assert response.status_code == 422


def test_unknown_run_returns_404() -> None:
    with TestClient(app) as client:
        assert client.get("/api/v1/runs/RUN-DOESNOTEXIST").status_code == 404


def test_workflow_graph_is_exposed_as_mermaid() -> None:
    with TestClient(app) as client:
        body = client.get("/api/v1/workflow/graph").json()
        assert "supervisor" in body["mermaid"]
        assert "jira" in body["mermaid"]
