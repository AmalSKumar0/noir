"""Independent safety enforcement for automated testing campaigns (decoupled from ML/intelligence)."""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from apps.projects.experiment_recommendations import PARAMETER_RULES, TYPE_PARAMETERS

from .models import ActiveFaultLease, TestingCampaign

DEFAULT_ALLOWED_ENVIRONMENTS = {"development", "dev", "staging", "stage", "test", "ci", "local"}
PRODUCTION_MARKERS = ("prod", "production", "live")
MAX_ACTIVE_CAMPAIGNS_PER_PROJECT = 3
MAX_DEFAULT_FAULT_DURATION_SECONDS = 120
TARGET_PATTERN = re.compile(r"^[a-zA-Z0-9_.\-]+$")


@dataclass
class SafetyCheckResult:
    allowed: bool
    reason: str = ""
    violations: List[str] = field(default_factory=list)


class CampaignSafetyEngine:
    """Enforces environment, target, fault, concurrency, and emergency-stop policies independently of AI."""

    def __init__(self, max_active_campaigns: int = MAX_ACTIVE_CAMPAIGNS_PER_PROJECT):
        self.max_active_campaigns = max_active_campaigns

    def _project_registered_targets(self, project) -> set:
        targets = set()
        profile = getattr(project, "profile", None)
        if profile and profile.docker_containers:
            for item in profile.docker_containers:
                if isinstance(item, str):
                    targets.add(item.strip().lower())
                elif isinstance(item, dict):
                    for key in ("name", "service", "id"):
                        if item.get(key):
                            targets.add(str(item[key]).strip().lower())
        return targets

    def validate_campaign_safety(self, campaign: TestingCampaign, check_quotas: bool = True) -> SafetyCheckResult:
        violations: List[str] = []

        if campaign.emergency_stopped:
            violations.append("Campaign emergency stop is active.")

        policy = campaign.safety_policy
        if policy is None:
            policy = {}
        if not isinstance(policy, dict):
            return SafetyCheckResult(
                allowed=False,
                reason="Invalid safety_policy configuration; execution denied.",
                violations=["safety_policy must be a valid JSON object."],
            )

        if policy.get("emergency_stop"):
            violations.append("Safety policy emergency_stop flag is set.")

        env = (campaign.environment or "").strip().lower()
        if not env:
            violations.append("Target environment must be specified.")
        else:
            is_prod = any(marker == env or marker in env.split("-") or marker in env.split("_") for marker in PRODUCTION_MARKERS)
            allowed_envs = {
                str(e).strip().lower()
                for e in (policy.get("allowed_environments") or DEFAULT_ALLOWED_ENVIRONMENTS)
                if str(e).strip()
            }
            if is_prod and not (campaign.production_authorized and policy.get("allow_production") is True):
                violations.append(
                    f"Production-targeted environment '{campaign.environment}' is disabled unless explicitly authorized."
                )
            elif env not in allowed_envs and not (is_prod and campaign.production_authorized):
                violations.append(
                    f"Environment '{campaign.environment}' is not in the campaign safety allowlist ({sorted(allowed_envs)})."
                )

        if campaign.max_total_attempts < 1 or campaign.max_total_attempts > 100:
            violations.append("max_total_attempts must be between 1 and 100.")
        if campaign.max_attempts_per_test < 1 or campaign.max_attempts_per_test > 20:
            violations.append("max_attempts_per_test must be between 1 and 20.")
        if campaign.max_concurrency < 1 or campaign.max_concurrency > 8:
            violations.append("max_concurrency must be between 1 and 8.")
        if campaign.max_duration_seconds < 10 or campaign.max_duration_seconds > 7200:
            violations.append("max_duration_seconds must be between 10 and 7200.")
        if campaign.execution_timeout_seconds < 5 or campaign.execution_timeout_seconds > 900:
            violations.append("execution_timeout_seconds must be between 5 and 900.")

        if check_quotas:
            active_count = TestingCampaign.objects.filter(
                project=campaign.project,
                status__in=[
                    TestingCampaign.Status.QUEUED,
                    TestingCampaign.Status.RUNNING,
                    TestingCampaign.Status.PAUSING,
                    TestingCampaign.Status.PAUSED,
                ],
            ).exclude(pk=campaign.pk).count()
            if active_count >= self.max_active_campaigns:
                violations.append(
                    f"Project quota reached: {active_count} active campaigns (limit {self.max_active_campaigns})."
                )

        fault_cfg = campaign.approved_fault_config or {}
        if fault_cfg:
            fault_violations = self.validate_fault_config(campaign, fault_cfg, policy)
            violations.extend(fault_violations)

        if violations:
            return SafetyCheckResult(allowed=False, reason=violations[0], violations=violations)
        return SafetyCheckResult(allowed=True, reason="Safety checks passed.")

    def validate_fault_config(
        self,
        campaign: TestingCampaign,
        fault_cfg: Dict[str, Any],
        policy: Optional[Dict[str, Any]] = None,
    ) -> List[str]:
        violations: List[str] = []
        if not isinstance(fault_cfg, dict):
            return ["approved_fault_config must be a JSON object."]

        policy = policy if isinstance(policy, dict) else (campaign.safety_policy if isinstance(campaign.safety_policy, dict) else {})
        fault_type = str(fault_cfg.get("fault_type") or "").strip()
        target = str(fault_cfg.get("target") or "").strip()
        params = fault_cfg.get("parameters") or {}

        if not fault_type:
            return ["Fault configuration is missing fault_type."]
        if fault_type not in TYPE_PARAMETERS:
            violations.append(f"Unsupported fault type '{fault_type}'.")
            return violations

        allowed_faults = policy.get("allowed_fault_types")
        if allowed_faults is not None and fault_type not in set(allowed_faults):
            violations.append(f"Fault type '{fault_type}' is not allowed by campaign safety_policy.")

        if not target or not TARGET_PATTERN.match(target):
            violations.append("Fault target must be a valid container/service identifier.")
        else:
            allowed_targets = {str(t).strip().lower() for t in (policy.get("allowed_targets") or []) if str(t).strip()}
            registered = self._project_registered_targets(campaign.project)
            if allowed_targets and target.lower() not in allowed_targets:
                violations.append(f"Target '{target}' is not in safety_policy allowed_targets.")
            elif registered and target.lower() not in registered:
                violations.append(f"Target '{target}' is not registered in project containers.")

        if not isinstance(params, dict):
            violations.append("Fault parameters must be a JSON object.")
            return violations

        permitted_params = TYPE_PARAMETERS[fault_type]
        unknown = set(params.keys()) - permitted_params
        if unknown:
            violations.append(f"Unsupported fault parameter(s) for {fault_type}: {sorted(unknown)}.")

        max_fault_dur = int(policy.get("max_fault_duration_seconds") or MAX_DEFAULT_FAULT_DURATION_SECONDS)
        for name, value in params.items():
            if name not in PARAMETER_RULES:
                continue
            minimum, maximum, expected_type = PARAMETER_RULES[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or (expected_type is int and isinstance(value, float)):
                violations.append(f"Fault parameter '{name}' has invalid type.")
                continue
            if not (minimum <= value <= maximum):
                violations.append(f"Fault parameter '{name}' ({value}) is outside safe bounds [{minimum}, {maximum}].")
            if name == "duration" and value > max_fault_dur:
                violations.append(f"Fault duration {value}s exceeds policy limit ({max_fault_dur}s).")

        max_intensity = policy.get("max_intensity") or {}
        if isinstance(max_intensity, dict):
            for key, cap in max_intensity.items():
                if key in params and isinstance(params[key], (int, float)) and isinstance(cap, (int, float)):
                    if params[key] > cap:
                        violations.append(f"Fault intensity '{key}' ({params[key]}) exceeds policy max_intensity ({cap}).")

        return violations

    def authorize_fault_dispatch(self, campaign: TestingCampaign, target: str, fault_cfg: Dict[str, Any]) -> SafetyCheckResult:
        """Verify runtime safety and blast-radius isolation immediately before dispatching a fault."""
        base = self.validate_campaign_safety(campaign, check_quotas=False)
        if not base.allowed:
            return base

        fault_violations = self.validate_fault_config(campaign, fault_cfg, campaign.safety_policy)
        if fault_violations:
            return SafetyCheckResult(allowed=False, reason=fault_violations[0], violations=fault_violations)

        policy = campaign.safety_policy if isinstance(campaign.safety_policy, dict) else {}
        max_concurrent_faults = int(policy.get("max_concurrent_faults") or 1)

        active_on_target = ActiveFaultLease.objects.filter(
            project=campaign.project,
            target=target,
            status__in=[ActiveFaultLease.Status.ACTIVE, ActiveFaultLease.Status.CLEANUP_REQUESTED],
        ).exists()
        if active_on_target:
            return SafetyCheckResult(
                allowed=False,
                reason=f"Blast-radius guard: target '{target}' already has an active or uncleaned fault.",
                violations=[f"Conflicting active fault on target '{target}'."],
            )

        active_project_faults = ActiveFaultLease.objects.filter(
            project=campaign.project,
            status__in=[ActiveFaultLease.Status.ACTIVE, ActiveFaultLease.Status.CLEANUP_REQUESTED],
        ).count()
        if active_project_faults >= max_concurrent_faults:
            return SafetyCheckResult(
                allowed=False,
                reason=f"Concurrent fault quota reached ({active_project_faults}/{max_concurrent_faults}).",
                violations=["Concurrent fault limit reached."],
            )

        return SafetyCheckResult(allowed=True, reason="Fault dispatch authorized.")
