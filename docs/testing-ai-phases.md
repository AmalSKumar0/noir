# Testing Noir Local Intelligence & Deterministic Workflows (Phase 7)

Run these commands from the repository root with the project dependencies installed. All core workflows operate locally using deterministic policies and templates without `OPENAI_API_KEY`, Gemini, Groq, Ollama, or external AI network calls.

```sh
(cd backend && DATABASE_URL= PSQL_HOST= REDIS_URL= REDIS_HOST= ./venv/bin/python manage.py test apps.intelligence)
(cd backend && DATABASE_URL= PSQL_HOST= REDIS_URL= REDIS_HOST= ./venv/bin/python manage.py test apps.projects)
make test
(cd frontend && npm run lint && npm run build)
```

## Manual walkthrough

Use a project with an authenticated owner, a connected Git checkout, and a completed experiment with a failed criterion. Apply backend migrations with `./venv/bin/python manage.py migrate` from the `backend` directory.

1. **Report to draft (deterministic templates).** Open the failed criterion and select **Draft regression test**. Inspect the expected behavior and its evidence reference. Edit it, save, and reopen the report to verify the saved assertion.
2. **Requirement to draft (templates or explicit structure).** Enter a requirement matching supported deterministic templates (e.g., “Retry failed jobs. Show the final outcome.”) or supply explicit structured behavior fields when prompted. Answer and save clarifying questions, generate a draft, and reopen it.
3. **Approved execution & deterministic loop (`--adaptive`).** Preview and approve a test mapping, download it into the project's pytest tests, and run `noir regression --adaptive 5 <source-id> <index> <revision> tests/<file>` (or the compatibility alias `--ai-loop 5`). Refresh run history and verify the persisted decision, policy rule, remaining budget, and model availability status (`unavailable`).
4. **Case history.** Import JUnit reports with the same test ID, clean commit, environment, and series. Verify flaky candidates and deterministic failure-group summaries.
5. **PR selection.** Configure `noir.test-map.json` and run `noir recommend --base main --environment ci`. Verify deterministic explanations and evaluation metrics.
6. **Next experiment.** Open the fault panel and choose **Suggest next experiment**. Verify deterministic coverage-gap and recovery-gap proposals without queuing new faults automatically.
