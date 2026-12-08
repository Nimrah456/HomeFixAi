"""Tests for quantitative evaluation pipeline and hybrid retrieval superiority over baseline."""


def test_evaluation_endpoint_and_ablation_metrics(client):
    res = client.post("/api/v1/evaluation/run")
    assert res.status_code == 200
    report = res.json()
    assert len(report["pipelines"]) == 4

    by_name = {p["pipeline_name"]: p for p in report["pipelines"]}
    baseline = by_name["baseline_dense"]
    full = by_name["fieldpulse_full"]

    assert full["dataset_size"] == 30
    assert full["recall_at_5"] >= baseline["recall_at_5"]
    assert full["mrr"] >= baseline["mrr"]
    assert full["root_cause_top1_accuracy"] > baseline["root_cause_top1_accuracy"]
    assert full["hazard_detection_recall"] >= 0.9
