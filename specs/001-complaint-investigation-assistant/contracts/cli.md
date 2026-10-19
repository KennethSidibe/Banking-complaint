# CLI Contract: `complaints` (Sprint 1 setup utility)

Installed through `pyproject.toml` `[project.scripts]`. Every command logs structured JSON to
stderr and prints human-readable output to stdout. `--json` switches stdout to JSON.
Exit codes: `0` ok, `1` validation failure, `2` usage error, `3` dependency or IO error.

| Command | Effect | Output / exit |
|---|---|---|
| `complaints db init [--path P]` | Creates the schema from `schema.sql` (fails if the DB exists, unless `--force`) | 0 / 3 |
| `complaints db seed [--fixtures data/seed]` | Loads synthetic fixtures in FK order inside one transaction | Row counts per table; 0 / 1 on a fixture validation error |
| `complaints db reset` | `init --force`, then `seed`, then `policies index` | Same as above. Deterministic: two resets produce identical row content. |
| `complaints db validate` | Runs integrity checks: FKs, ID formats, complaint↔account ownership, no orphan links, immutable narrative trigger present, audit triggers present | Lists failed checks; 0 if none, 1 otherwise |
| `complaints db summary` | Counts complaints by status, category and urgency; transactions per type; policies indexed | Table; 0 |
| `complaints queries run [--check]` | Runs every `sql/queries/*.sql` and, with `--check`, compares against `*.expected.json` | Pass/fail per query; 0 / 1 |
| `complaints policies index [--dir data/policies]` | Chunks markdown policies and rebuilds the FTS5 index. Rejects docs missing front-matter fields. | Docs and chunks indexed; 0 / 1 |
| `complaints intake ingest FILE.jsonl` | Captures complaints (synthetic channel feed), then runs intake extraction and triage as `SYSTEM` (CL-003) | Count captured; per-complaint urgency; 0 / 1 on invalid input |
| `complaints intake run CMP-YYYY-NNNNN` | Re-runs extraction for one complaint (new `run_id`) and prints fields with spans | 0 |
| `complaints investigate CMP-YYYY-NNNNN --as USR-NNNN` | Runs the workflow from the CLI and prints the CaseSummary | 0; 1 if halted |
| `complaints eval run --suite intake [--dataset eval/datasets/intake_v1] [--llm fake\|anthropic]` | Sprint 1 intake prototype evaluation: field accuracy, invented values, failure categories (SC-011) | 0 if ≥ 90% and 0 invented, 1 otherwise |
| `complaints eval run --suite investigation [--dataset eval/datasets/v1] [--llm fake\|anthropic] [--clock simulated]` | Runs the investigation eval set and writes `eval/results/<UTC timestamp>/cases.jsonl` and `metrics.json` | Metrics vs SC targets; 0 if all targets met, 1 otherwise |
