from collections import Counter

from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response

from apps.intelligence.contracts import EngineMode
from apps.intelligence.templates import recommend_chaos_experiments

from .chaos_reporting import DEFAULT_HYPOTHESES, generate_experiment_report
from .models import FaultInjection
from .regression_drafts import ProjectScopedView, redact


PARAMETER_RULES = {
    "duration": (1, 300, int),
    "timeout": (1, 60, int),
    "latency_ms": (1, 5000, int),
    "jitter_ms": (0, 1000, int),
    "loss_percent": (0.1, 100, float),
    "workers": (1, 16, int),
    "memory_mb": (16, 4096, int),
    "rto_target_seconds": (0.1, 300, float),
}

TYPE_PARAMETERS = {
    "container_stop": {"duration", "timeout", "rto_target_seconds"},
    "container_restart": {"timeout", "rto_target_seconds"},
    "network_delay": {"duration", "latency_ms", "jitter_ms", "rto_target_seconds"},
    "network_loss": {"duration", "loss_percent", "rto_target_seconds"},
    "cpu_stress": {"duration", "workers", "rto_target_seconds"},
    "memory_stress": {"duration", "memory_mb", "rto_target_seconds"},
}


class ExperimentProposalList(serializers.ListSerializer):
    def validate(self, proposals):
        if len({item["fault_type"] for item in proposals}) != len(proposals):
            raise serializers.ValidationError("Recommend each fault type at most once.")
        return proposals


class ExperimentProposal(serializers.Serializer):
    title = serializers.CharField(max_length=180)
    fault_type = serializers.ChoiceField(choices=FaultInjection.FaultType.choices)
    target = serializers.CharField(max_length=100, allow_blank=True)
    hypothesis = serializers.CharField(max_length=1000)
    expected_behavior = serializers.CharField(max_length=1500)
    pass_criteria = serializers.CharField(max_length=700)
    parameters = serializers.DictField()
    rationale = serializers.CharField(max_length=1000)
    evidence_run_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=10)
    open_questions = serializers.ListField(child=serializers.CharField(max_length=400), max_length=6)

    class Meta:
        list_serializer_class = ExperimentProposalList

    def validate(self, data):
        targets = self.context["targets"]
        evidence_ids = self.context["evidence_ids"]
        if data["target"] not in targets and (targets or data["target"]):
            raise serializers.ValidationError({"target": "Select a project target from the supplied list."})
        if not set(data["evidence_run_ids"]).issubset(evidence_ids):
            raise serializers.ValidationError({"evidence_run_ids": "Cite only supplied project experiments."})
        permitted = TYPE_PARAMETERS[data["fault_type"]]
        if set(data["parameters"]) - permitted:
            raise serializers.ValidationError({"parameters": "The proposal contains unsupported fault parameters."})
        for name, value in data["parameters"].items():
            minimum, maximum, expected_type = PARAMETER_RULES[name]
            if type(value) not in (int, float) or (expected_type is int and type(value) is not int):
                raise serializers.ValidationError({"parameters": f"{name} must be a numeric value."})
            if not minimum <= value <= maximum:
                raise serializers.ValidationError({"parameters": f"{name} is outside the supported range."})
        return data

def project_targets(project, faults):
    targets = set()
    profile = getattr(project, "profile", None)
    if profile:
        for container in profile.docker_containers or []:
            if isinstance(container, str):
                targets.add(container)
            elif isinstance(container, dict):
                targets.update(str(container[key]) for key in ("name", "service", "id") if container.get(key))
    if targets:
        return sorted(target for target in targets if len(target) <= 100)
    targets.update(fault.target for fault in faults if fault.target)
    return sorted(target for target in targets if target and len(target) <= 100)


def report_evidence(fault):
    report = generate_experiment_report(fault)
    hypothesis = report.get("hypothesis") or {}
    metrics = report.get("experiment_metrics") or {}
    recovery = report.get("recovery") or {}
    return {
        "id": fault.pk,
        "fault_type": fault.fault_type,
        "target": fault.target,
        "date": fault.completed_at.isoformat() if fault.completed_at else fault.requested_at.isoformat(),
        "hypothesis": redact(hypothesis.get("hypothesis") or ""),
        "expected_behavior": redact(hypothesis.get("expected_behavior") or ""),
        "observed_behavior": redact(hypothesis.get("observed_behavior") or ""),
        "verdict": hypothesis.get("verdict", "UNKNOWN"),
        "availability_percent": metrics.get("availability_percent"),
        "p95_latency_ms": metrics.get("p95_latency_ms"),
        "recovery_status": recovery.get("status"),
        "recovery_time_seconds": recovery.get("recovery_time_seconds"),
        "findings": [redact(item.get("title") or item.get("description") or "") for item in report.get("findings", [])[:5]],
    }


class ExperimentRecommendationsView(ProjectScopedView):
    def post(self, request, **kwargs):
        supported = [value for value, _ in FaultInjection.FaultType.choices]
        recent_faults = list(self.project.fault_injections.filter(
            status=FaultInjection.Status.COMPLETED,
        ).order_by("-completed_at", "-requested_at")[:30])
        counts = Counter(fault.fault_type for fault in recent_faults)
        latest = {}
        for fault in recent_faults:
            latest.setdefault(fault.fault_type, fault.pk)
        targets = project_targets(self.project, recent_faults)
        evidence = [report_evidence(fault) for fault in recent_faults[:15]]
        coverage = [{
            "fault_type": fault_type,
            "completed_experiments": counts[fault_type],
            "latest_experiment_id": latest.get(fault_type),
        } for fault_type in supported]
        raw_proposals = recommend_chaos_experiments(
            supported_types=supported,
            coverage=coverage,
            targets=targets,
            evidence=evidence,
            default_hypotheses=DEFAULT_HYPOTHESES,
            type_parameters=TYPE_PARAMETERS,
            parameter_rules=PARAMETER_RULES,
        )
        proposal_form = ExperimentProposal(data=raw_proposals, many=True, context={
            "targets": targets, "evidence_ids": {item["id"] for item in evidence},
        })
        proposal_form.is_valid(raise_exception=True)
        proposals = proposal_form.validated_data
        return Response({
            "engine_mode": EngineMode.DETERMINISTIC_LOCAL,
            "ml_model_available": False,
            "coverage": coverage,
            "available_targets": targets,
            "proposals": [
                {**proposal, "priority": index + 1}
                for index, proposal in enumerate(proposals)
            ],
            "generated_at": timezone.now(),
        })
