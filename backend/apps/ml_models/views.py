"""REST API views for Phases 11-14: Noir-Predict, Model Registry, Adaptive Engine, and Noir-Detect."""

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response

from apps.lab.models import LabDatasetVersion
from apps.projects.regression_drafts import ProjectScopedView

from .adaptive_engine import AdaptiveDecisionArbiter
from .detect_pipeline import AnomalyDetector, NoirDetectTrainer
from .models import (
    AdaptiveDecisionRecord,
    AdaptivePolicy,
    AdaptiveSimulationResult,
    AnomalyBaseline,
    AnomalyEvent,
    ModelDriftReport,
    RegisteredModel,
    ShadowPredictionRecord,
)
from .monitoring import evaluate_model_monitoring
from .predict_pipeline import NoirPredictPredictor, NoirPredictTrainer, NoirPredictTrainingError
from .registry import (
    ModelLifecycleError,
    compare_champion_vs_challenger,
    rollback_to_version,
    transition_model_state,
)
from .simulator import AdaptivePolicySimulator


def _serialize_model(m: RegisteredModel, include_artifact_meta: bool = True) -> dict:
    data = {
        "id": m.pk,
        "model_uid": str(m.model_uid),
        "project_id": m.project_id,
        "capability": m.capability,
        "name": m.name,
        "version": m.version,
        "version_label": m.version_label,
        "algorithm": m.algorithm,
        "lifecycle_state": m.lifecycle_state,
        "is_champion": m.is_champion,
        "dataset_version_id": m.dataset_version_id,
        "feature_schema_version": m.feature_schema_version,
        "training_config": m.training_config,
        "baseline_metrics": m.baseline_metrics,
        "validation_metrics": m.validation_metrics,
        "calibration_metrics": m.calibration_metrics,
        "test_metrics": m.test_metrics,
        "unseen_variant_metrics": m.unseen_variant_metrics,
        "artifact_sha256": m.artifact_sha256,
        "quarantine_reason": m.quarantine_reason,
        "approved_at": m.approved_at.isoformat() if m.approved_at else None,
        "deployed_at": m.deployed_at.isoformat() if m.deployed_at else None,
        "created_at": m.created_at.isoformat(),
    }
    if include_artifact_meta:
        art = m.artifact_json or {}
        data["artifact_summary"] = {
            "schema": art.get("schema"),
            "regularization_c": art.get("regularization_c"),
            "feature_count": len(((art.get("vectorizer") or {}).get("feature_names") or art.get("feature_names") or [])),
            "calibrator": art.get("calibrator"),
        }
    return data


def _serialize_anomaly(ev: AnomalyEvent) -> dict:
    return {
        "id": ev.pk,
        "event_uid": str(ev.event_uid),
        "project_id": ev.project_id,
        "test_run_id": ev.test_run_id,
        "campaign_id": ev.campaign_id,
        "registered_model_id": ev.registered_model_id,
        "environment": ev.environment,
        "test_id": ev.test_id,
        "status": ev.status,
        "detection_method": ev.detection_method,
        "anomaly_type": ev.anomaly_type,
        "severity_score": ev.severity_score,
        "severity_label": ev.severity_label,
        "expected_during_fault": ev.expected_during_fault,
        "observed_metrics": ev.observed_metrics,
        "explanation": ev.explanation,
        "occurrence_count": ev.occurrence_count,
        "first_seen_at": ev.first_seen_at.isoformat(),
        "last_seen_at": ev.last_seen_at.isoformat(),
        "resolved_at": ev.resolved_at.isoformat() if ev.resolved_at else None,
    }


class ModelListView(ProjectScopedView):
    def get(self, request, **kwargs):
        capability = request.query_params.get("capability")
        qs = RegisteredModel.objects.filter(project=self.project)
        if capability:
            qs = qs.filter(capability=capability)
        return Response([_serialize_model(m) for m in qs[:100]])


class ModelTrainView(ProjectScopedView):
    throttle_scope = "model_train"

    def post(self, request, **kwargs):
        capability = serializers.ChoiceField(choices=RegisteredModel.CapabilityChoice.values).run_validation(
            request.data.get("capability", "Noir-Predict")
        )
        dataset_id = serializers.IntegerField(min_value=1, allow_null=True).run_validation(request.data.get("dataset_id"))
        if dataset_id:
            dataset = get_object_or_404(LabDatasetVersion, pk=dataset_id, project=self.project)
        else:
            dataset = LabDatasetVersion.objects.filter(project=self.project).order_by("-version", "-created_at").first()
            if dataset is None:
                return Response({"detail": "No Noir Lab dataset exists for this project yet."}, status=status.HTTP_400_BAD_REQUEST)

        if capability == "Noir-Detect":
            name = str(request.data.get("name") or "noir-detect-iforest")
            contamination = serializers.FloatField(min_value=0.000001, max_value=0.5).run_validation(
                request.data.get("contamination", 0.05)
            )
            try:
                out = NoirDetectTrainer().train_from_dataset(
                    project=self.project,
                    user=request.user,
                    dataset=dataset,
                    name=name,
                    contamination=contamination,
                )
            except ValueError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            return Response(
                {
                    "model": _serialize_model(out["model"]),
                    "baselines_created": out["baselines_created"],
                },
                status=status.HTTP_201_CREATED,
            )

        name = str(request.data.get("name") or "noir-predict-logreg")
        try:
            model = NoirPredictTrainer().train_from_dataset(
                project=self.project,
                user=request.user,
                dataset=dataset,
                name=name,
            )
        except NoirPredictTrainingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_serialize_model(model), status=status.HTTP_201_CREATED)


class ModelDetailView(ProjectScopedView):
    def get(self, request, model_id, **kwargs):
        m = get_object_or_404(RegisteredModel, pk=model_id, project=self.project)
        data = _serialize_model(m)
        data["promotion_events"] = [
            {
                "id": ev.pk,
                "from_state": ev.from_state,
                "to_state": ev.to_state,
                "reason": ev.reason,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in m.promotion_events.all()[:50]
        ]
        return Response(data)


class ModelTransitionView(ProjectScopedView):
    def post(self, request, model_id, **kwargs):
        m = get_object_or_404(RegisteredModel, pk=model_id, project=self.project)
        to_state = str(request.data.get("to_state") or "").upper()
        reason = str(request.data.get("reason") or "")
        try:
            updated = transition_model_state(m.pk, to_state, actor=request.user, reason=reason)
        except ModelLifecycleError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_serialize_model(updated))


class ModelCompareView(ProjectScopedView):
    def post(self, request, **kwargs):
        challenger_id = request.data.get("challenger_id")
        champion_id = request.data.get("champion_id")
        if not challenger_id:
            return Response({"detail": "challenger_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        challenger = get_object_or_404(RegisteredModel, pk=challenger_id, project=self.project)
        champion = get_object_or_404(RegisteredModel, pk=champion_id, project=self.project) if champion_id else None
        return Response(compare_champion_vs_challenger(self.project, challenger, champion))


class ModelRollbackView(ProjectScopedView):
    def post(self, request, **kwargs):
        capability = str(request.data.get("capability") or "Noir-Predict")
        target_id = request.data.get("model_id")
        reason = str(request.data.get("reason") or "Operator rollback")
        try:
            rolled = rollback_to_version(
                project=self.project,
                capability=capability,
                target_model_id=target_id,
                actor=request.user,
                reason=reason,
            )
        except (ModelLifecycleError, RegisteredModel.DoesNotExist) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_serialize_model(rolled))


class ModelPredictView(ProjectScopedView):
    def post(self, request, **kwargs):
        model_id = request.data.get("model_id")
        model = get_object_or_404(RegisteredModel, pk=model_id, project=self.project) if model_id else None
        res = NoirPredictPredictor().predict(
            project=self.project,
            features=request.data.get("features") or {},
            model=model,
            environment=str(request.data.get("environment") or "development"),
            allow_shadow_models=bool(request.data.get("allow_shadow_models", True)),
            record_shadow=bool(request.data.get("record_shadow", True)),
        )
        return Response(res)


class ModelMonitoringView(ProjectScopedView):
    def get(self, request, model_id, **kwargs):
        m = get_object_or_404(RegisteredModel, pk=model_id, project=self.project)
        reports = ModelDriftReport.objects.filter(project=self.project, registered_model=m)[:20]
        return Response({
            "model": _serialize_model(m),
            "shadow_prediction_count": ShadowPredictionRecord.objects.filter(
                project=self.project, registered_model=m
            ).count(),
            "drift_reports": [
                {
                    "id": r.pk,
                    "sample_count": r.sample_count,
                    "max_psi": r.max_psi,
                    "drift_detected": r.drift_detected,
                    "alert_level": r.alert_level,
                    "feature_psi_scores": r.feature_psi_scores,
                    "feature_ks_pvalues": r.feature_ks_pvalues,
                    "performance_metrics": r.performance_metrics,
                    "recommendation": r.recommendation,
                    "created_at": r.created_at.isoformat(),
                }
                for r in reports
            ],
        })

    def post(self, request, model_id, **kwargs):
        m = get_object_or_404(RegisteredModel, pk=model_id, project=self.project)
        auto_q = bool(request.data.get("auto_quarantine", False))
        report = evaluate_model_monitoring(
            project=self.project,
            model=m,
            auto_quarantine_on_severe_degradation=auto_q,
            actor=request.user,
        )
        m.refresh_from_db()
        return Response({
            "report_id": report.pk,
            "sample_count": report.sample_count,
            "max_psi": report.max_psi,
            "drift_detected": report.drift_detected,
            "alert_level": report.alert_level,
            "performance_metrics": report.performance_metrics,
            "recommendation": report.recommendation,
            "model_lifecycle_state": m.lifecycle_state,
        })


class AdaptivePoliciesView(ProjectScopedView):
    def get(self, request, **kwargs):
        policies = AdaptivePolicy.objects.filter(project=self.project)[:50]
        decisions = AdaptiveDecisionRecord.objects.filter(project=self.project)[:50]
        simulations = AdaptiveSimulationResult.objects.filter(project=self.project)[:20]
        return Response({
            "policies": [
                {
                    "id": p.pk,
                    "name": p.name,
                    "mode": p.mode,
                    "rollout_stage": p.rollout_stage,
                    "confidence_level": p.confidence_level,
                    "max_acceptable_failure_risk": p.max_acceptable_failure_risk,
                    "remaining_budget_risk_threshold": p.remaining_budget_risk_threshold,
                    "min_attempts_before_early_stop": p.min_attempts_before_early_stop,
                    "active_model_id": p.active_model_id,
                    "created_at": p.created_at.isoformat(),
                }
                for p in policies
            ],
            "recent_decisions": [
                {
                    "id": d.pk,
                    "mode": d.mode,
                    "recommended_action": d.recommended_action,
                    "final_action": d.final_action,
                    "override_applied": d.override_applied,
                    "override_reason": d.override_reason,
                    "p_immediate_failure": d.p_immediate_failure,
                    "p_remaining_budget_failure": d.p_remaining_budget_failure,
                    "statistical_upper_risk_bound": d.statistical_upper_risk_bound,
                    "remaining_budget": d.remaining_budget,
                    "model_version": d.model_version,
                    "created_at": d.created_at.isoformat(),
                }
                for d in decisions
            ],
            "simulations": [
                {
                    "id": s.pk,
                    "dataset_version_id": s.dataset_version_id,
                    "sequences_evaluated": s.sequences_evaluated,
                    "baseline_total_attempts": s.baseline_total_attempts,
                    "adaptive_total_attempts": s.adaptive_total_attempts,
                    "attempts_saved": s.attempts_saved,
                    "savings_percent": s.savings_percent,
                    "failures_missed": s.failures_missed,
                    "missed_failure_rate": s.missed_failure_rate,
                    "passed_acceptance": s.passed_acceptance,
                    "summary": s.summary,
                    "created_at": s.created_at.isoformat(),
                }
                for s in simulations
            ],
        })

    def post(self, request, **kwargs):
        active_model_id = request.data.get("active_model_id")
        active_model = (
            get_object_or_404(RegisteredModel, pk=active_model_id, project=self.project)
            if active_model_id
            else None
        )
        p = AdaptivePolicy.objects.create(
            project=self.project,
            created_by=request.user,
            name=str(request.data.get("name") or "default-adaptive-policy"),
            mode=str(request.data.get("mode") or AdaptivePolicy.Mode.SHADOW),
            rollout_stage=str(request.data.get("rollout_stage") or AdaptivePolicy.RolloutStage.SHADOW_ONLY),
            approved_environments=list(request.data.get("approved_environments") or ["development", "lab-local"]),
            confidence_level=float(request.data.get("confidence_level") or 0.95),
            max_acceptable_failure_risk=float(request.data.get("max_acceptable_failure_risk") or 0.08),
            remaining_budget_risk_threshold=float(request.data.get("remaining_budget_risk_threshold") or 0.20),
            min_attempts_before_early_stop=int(request.data.get("min_attempts_before_early_stop") or 3),
            require_state_reset_for_early_stop=bool(request.data.get("require_state_reset_for_early_stop", True)),
            active_model=active_model,
        )
        return Response({"id": p.pk, "name": p.name, "mode": p.mode, "rollout_stage": p.rollout_stage}, status=status.HTTP_201_CREATED)


class AdaptiveSimulateView(ProjectScopedView):
    def post(self, request, **kwargs):
        dataset_id = request.data.get("dataset_id")
        dataset = (
            get_object_or_404(LabDatasetVersion, pk=dataset_id, project=self.project)
            if dataset_id
            else LabDatasetVersion.objects.filter(project=self.project).order_by("-version").first()
        )
        if dataset is None:
            return Response({"detail": "No Noir Lab dataset available for simulation."}, status=status.HTTP_400_BAD_REQUEST)
        policy_id = request.data.get("policy_id")
        policy = get_object_or_404(AdaptivePolicy, pk=policy_id, project=self.project) if policy_id else None
        model_id = request.data.get("model_id")
        model = get_object_or_404(RegisteredModel, pk=model_id, project=self.project) if model_id else None
        res = AdaptivePolicySimulator().simulate_dataset(
            project=self.project,
            dataset=dataset,
            policy=policy,
            model=model,
            mode=str(request.data.get("mode") or AdaptivePolicy.Mode.STATISTICAL_ADAPTIVE),
        )
        return Response({
            "id": res.pk,
            "sequences_evaluated": res.sequences_evaluated,
            "baseline_total_attempts": res.baseline_total_attempts,
            "adaptive_total_attempts": res.adaptive_total_attempts,
            "attempts_saved": res.attempts_saved,
            "savings_percent": res.savings_percent,
            "failures_missed": res.failures_missed,
            "missed_failure_rate": res.missed_failure_rate,
            "passed_acceptance": res.passed_acceptance,
            "summary": res.summary,
        }, status=status.HTTP_201_CREATED)


class AdaptiveEvaluateView(ProjectScopedView):
    def post(self, request, **kwargs):
        policy_id = request.data.get("policy_id")
        policy = get_object_or_404(AdaptivePolicy, pk=policy_id, project=self.project) if policy_id else None
        decision = AdaptiveDecisionArbiter().decide(
            project=self.project,
            execution_outcome=str(request.data.get("execution_outcome") or "passed"),
            attempt_number=int(request.data.get("attempt_number") or 1),
            max_attempts=int(request.data.get("max_attempts") or 5),
            consecutive_passes=int(request.data.get("consecutive_passes") or 1),
            failures_observed=int(request.data.get("failures_observed") or 0),
            environment=str(request.data.get("environment") or "development"),
            features=request.data.get("features") or {},
            policy=policy,
            attempts_independent=bool(request.data.get("attempts_independent", True)),
            anomaly_severity=request.data.get("anomaly_severity"),
        )
        return Response(decision)


class AnomalyListAssessView(ProjectScopedView):
    def get(self, request, **kwargs):
        events = AnomalyEvent.objects.filter(project=self.project)[:100]
        baselines = AnomalyBaseline.objects.filter(project=self.project)[:50]
        return Response({
            "events": [_serialize_anomaly(ev) for ev in events],
            "baselines": [
                {
                    "id": b.pk,
                    "environment": b.environment,
                    "scenario_or_test_id": b.scenario_or_test_id,
                    "workload_profile": b.workload_profile,
                    "fault_type": b.fault_type,
                    "sample_count": b.sample_count,
                    "metric_stats": b.metric_stats,
                }
                for b in baselines
            ],
        })

    def post(self, request, **kwargs):
        assessment = AnomalyDetector().assess(
            project=self.project,
            test_id=str(request.data.get("test_id") or "default"),
            environment=str(request.data.get("environment") or "lab-local"),
            features=request.data.get("features") or {},
            workload_profile=str(request.data.get("workload_profile") or "steady"),
            fault_type=str(request.data.get("fault_type") or "none"),
            fault_expected=bool(request.data.get("fault_expected", False)),
            persist_event=bool(request.data.get("persist_event", True)),
        )
        return Response(assessment)


class AnomalyEventActionView(ProjectScopedView):
    def post(self, request, event_id, **kwargs):
        ev = get_object_or_404(AnomalyEvent, pk=event_id, project=self.project)
        action = str(request.data.get("action") or "acknowledge").lower()
        if action == "acknowledge":
            ev.status = AnomalyEvent.Status.ACKNOWLEDGED
        elif action == "resolve":
            ev.status = AnomalyEvent.Status.RESOLVED
            ev.resolved_at = timezone.now()
        elif action == "dismiss":
            ev.status = AnomalyEvent.Status.DISMISSED
            ev.resolved_at = timezone.now()
        else:
            return Response({"detail": "Unsupported anomaly action."}, status=status.HTTP_400_BAD_REQUEST)
        ev.save()
        return Response(_serialize_anomaly(ev))
