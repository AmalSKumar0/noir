# Finding a breaking point in Noir Lab

A breakpoint campaign runs the Noir Lab shop's database dependency in process. It varies the network-delay setting while holding a simulated CPU-worker setting fixed. The result answers a specific question for a particular shop variant, seed pair and latency limit. At which tested delay does this workload first breach the limit? The campaign also checks whether the two fault settings had to overlap to reproduce that breach.

## Run a campaign

From the repository root, run the default experiment with Python's standard library. The standalone command writes the complete JSON report to stdout.

```sh
python3 noir-lab/breakpoint_campaign.py > breakpoint.json
```

With the updated backend running and the CLI authenticated and connected to a project, use the project command. Build the CLI from this checkout or run it directly with Go.

```sh
cd cli
go run . lab breakpoint --limit-ms 60 --workers 1 --max-delay-ms 240 --json
```

The CLI calls `POST /api/project/<project_id>/lab/breakpoint/`. The endpoint accepts the following JSON settings and returns HTTP 201 and a project test-run ID when the experiment finishes. Read the outcome to determine whether a breach occurred. The backend stores the full report in that test run's logs. The standalone Python command uses the same runner and writes no database records.

| JSON setting | Default | Meaning |
| --- | --- | --- |
| `variant` | `healthy_v1` | Shop variant from the existing Noir Lab scenario catalog |
| `limit_ms` | 60 | Maximum passing modeled dependency latency, inclusive, from 1 through 500 ms |
| `workers` | 1 | Simulated CPU delay level from 0 through 4. Zero selects a network-delay-only experiment |
| `max_delay_ms` | 240 | Maximum injected network-delay setting, from 10 through 400 ms in multiples of 10 |
| `seed` | 42 | The two repeat trials use this seed and its successor |

## Trial sequence

1. Create a fresh shop fixture and probe the database dependency. A passing probe returns status 200 and modeled latency at or below the configured limit.
2. Apply the network-delay setting and probe once to capture its individual effect.
3. Keep that setting active and probe again with the requested simulated CPU delay. The second probe determines the trial verdict.
4. Clear the network fault and probe recovery with zero simulated workers. The CPU delay applies only during its probe. Close the SQLite fixture and join its worker on exit.
5. Repeat with the second seed. A failed baseline or recovery stops the campaign immediately. Disagreement on the combined verdict yields an inconclusive result.

## How the planner chooses a setting

The planner first measures zero network delay with the chosen CPU setting, then the upper network-delay bound. When those settings bracket a failure, it fits a line through the two endpoint mean latencies. It predicts the first 10 ms grid setting over the limit, measures it, and updates the interval using the repeated verdict. A failing HTTP-style status or a nonpositive slope selects the interval midpoint instead. Each new candidate lies strictly inside the previous interval. With the widest allowed range, at most 41 distinct grid settings and one additional control are tested.

The planner stops when the passing and failing settings are adjacent on the grid. It then repeats the failing setting with zero simulated workers under the same request order and seeds. A passing delay-only control and passing CPU-only control support `requires_combination_in_trials: true`.

This is a small, per-campaign numerical predictor. It uses observations from the current run and does not update the Phase 11–14 model registry or fine-tune model weights. The search assumes a monotonic response across the selected interval. Intermittent variants can violate that assumption, and agreement across two seeds provides limited evidence.

## Reading the evidence

For the default healthy fixture, 130 ms passes and 140 ms fails with one simulated worker. The injected delay is a configuration value. The fixture models 2 ms base latency, one quarter of the configured network delay, and 25 ms per simulated worker. The combined observations at the two boundaries are therefore 59.5 ms and 62 ms. At 140 ms the network delay alone produces 37 ms, and the CPU setting alone produces 27 ms. Both satisfy the 60 ms limit.

Each `steps` entry records the settings, the reason the planner selected them, and raw status and modeled latency for each trial phase. This evidence describes the fixture's dependency calls. Measuring deployed application latency, host resource pressure, or p95 over a traffic window requires different instrumentation.

| Outcome | Interpretation |
| --- | --- |
| `boundary_found` | Both repeats agree at adjacent passing and failing settings. Consult the delay-only control for attribution |
| `no_failure_observed` | The CPU-only and upper-bound probes passed. Intermediate settings were not swept |
| `control_failed` | The combined probe already failed at zero network delay |
| `baseline_failed` | The fresh fixture breached the criterion before injection |
| `recovery_failed` | A post-clear probe breached the criterion. Inspect the last trial |
| `inconclusive` | Repeat trials disagreed on the verdict |

## Verify the implementation

Run the focused API tests from the repository root. They check the boundary, combination attribution, recovery evidence, stored project result, validation and early stops.

```sh
cd backend
DATABASE_URL= PSQL_HOST= REDIS_URL= REDIS_HOST= ./venv/bin/python manage.py test \
  apps.lab.tests.NoirLabTests.test_breakpoint_campaign_boundary_and_evidence \
  apps.lab.tests.NoirLabTests.test_breakpoint_campaign_validates_and_stops
```

The runner lives in `noir-lab/breakpoint_campaign.py`, the simulated dependency in `noir-lab/applications/shop_service.py`, the project endpoint in `backend/apps/lab/views.py`, and the CLI entry point in `cli/cmd/lab.go`.
