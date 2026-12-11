# Noir Lab — Isolated Experimental Environment (Phase 10)

Noir Lab is a self-hosted, reproducible, isolated application and fault-scenario suite for generating labelled execution telemetry datasets using Noir's campaign, telemetry, and safety pipelines.

## Isolation & Safety

- Binds strictly to `127.0.0.1` (never exposed publicly).
- Uses isolated `noir-lab-net` networking and bounded CPU/memory limits in `docker-compose.yml`.
- Contains no production credentials or external AI dependencies.
- Ground-truth variant defect metadata is stored strictly for dataset labelling and excluded from predictive input features.

## Quickstart (Local Python or Docker Compose)

```sh
# Local Python runner (used automatically by Noir Lab experiments & tests)
python3 noir-lab/applications/shop_service.py --variant healthy_v1 --port 8099

# Or isolated Docker Compose stack
docker compose -f noir-lab/docker-compose.yml up -d
```

Run a [breakpoint campaign](../docs/lab-breakpoint-campaigns.md) to measure how simulated network and CPU delays interact in the shop fixture.
