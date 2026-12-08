# FieldPulse Reproducible Ablation Study — Evaluation Report

- **Run ID:** `51da2404-7d9e-49bf-a545-7d8092746da8`
- **Dataset Version:** `1.0`
- **Generated:** `2026-12-08T09:06:18.914773`

## Ablation Comparison Table

| Pipeline | Recall@1 | Recall@5 | MRR | NDCG@5 | Fault Top-1 | Dispatch Acc | Hazard Recall | P50 (ms) | P95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline Dense-Only RAG | 0.933 | 1.000 | 0.961 | 0.958 | 0.767 | 0.533 | 0.375 | 0.33 | 0.61 |
| BM25 Lexical-Only RAG | 1.000 | 1.000 | 1.000 | 0.985 | 0.833 | 0.533 | 0.375 | 0.39 | 0.76 |
| Hybrid Dense+BM25 (RRF) | 0.933 | 1.000 | 0.967 | 0.968 | 0.767 | 0.533 | 0.375 | 0.46 | 0.71 |
| FieldPulse Hybrid+Graph+Rerank | 1.000 | 1.000 | 1.000 | 0.997 | 1.000 | 0.933 | 1.000 | 1.25 | 2.28 |

## Charts

- `retrieval_comparison.png`
- `diagnostic_accuracy_and_latency.png`