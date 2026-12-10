# Noir Intelligence Engine — Phase 7 Architecture

## Overview

Phase 7 establishes the modular local intelligence foundation in `backend/apps/intelligence/` without external LLM or inference API dependencies (`OPENAI_API_KEY`, Gemini, Groq, Ollama).

## Separated Responsibilities

1. **Test Execution**: CLI `noir regression` executes approved pytest artifacts in the local workspace (`cli/cmd/regression.go`), enforcing SHA-256 digest verification, budget bounds, and signal cancellation.
2. **Execution Observation**: `ExecutionObservation`, `TelemetrySnapshot`, and `FaultConfigurationContract` (`apps/intelligence/contracts.py`) capture recorded outcomes, duration, and explicit telemetry availability without fabricating uncollected metrics.
3. **Intelligence & Prediction Interfaces**: `FeatureExtractor`, `IntelligenceProvider`, `IntelligenceProviderRegistry`, `PredictionRequest`, and `PredictionResponse` (`apps/intelligence/interfaces.py`) provide stable contracts for future Noir capabilities (`Noir-Predict`, `Noir-Detect`, `Noir-Plan`, `Noir-Diagnose`, `Noir-Explore`, `Noir-Policy`, `Noir-Learn`). In Phase 7, `DeterministicUnavailableProvider` explicitly reports `available=False` and `validation_status="unavailable"`.
4. **Decision-Making & Safety Enforcement (`Noir-Policy`)**: `NoirPolicyEngine` (`apps/intelligence/policies.py`) enforces deterministic precedence:
   - `STOP_UNSAFE` (unapproved test, out-of-bounds budget, safety violation)
   - `STOP_CANCELLED` (cancellation requested)
   - `STOP_EXECUTION_ERROR` (runner, fixture, or environment error)
   - `STOP_FAILURE` (assertion failure)
   - `STOP_BUDGET_EXHAUSTED` (fixed budget completed without failure)
   - `CONTINUE` (passed within approved budget)
   Future roadmap decisions (`NEXT_TEST`, `STOP_SUFFICIENT_EVIDENCE`, `EXPLORE_FAULT_PARAMETER`, `RUN_DIAGNOSTIC_TEST`) are defined in the contract but explicitly gated off in Phase 7.
5. **Explainable Local Reporting**: `apps/intelligence/reporting.py` produces structured `DecisionExplanation` records separating observed facts, suspected causes, uncertainties, supporting run IDs, and next checks.
6. **Persistence & Auditability**: `ExecutionDecision` (`apps/intelligence/models.py`) persists every Phase 7 decision idempotently alongside `TestRun` and `RegressionExecution` while preserving legacy `RegressionExecution.insight` reviews untouched.

## Legacy Limitations Documented

- Arbitrary natural-language requirement decomposition that does not match deterministic behavioral templates (`retry_policy`, `timeout_fallback`, `outcome_display`, `error_rejection`, `recovery_health`) returns `400 structured_input_required` and asks the developer for explicit structured behavior fields (`title`, exact `excerpt`, `questions`).
- ML probability scoring, anomaly detection, and statistical early stopping remain explicitly unavailable (`ml_model_available: false`) until real execution telemetry and validated models are built in Phases 9–13.
