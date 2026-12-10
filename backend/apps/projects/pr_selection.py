import fnmatch
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response

from apps.intelligence.reporting import build_pr_selection_explanation

from .models import PullRequestTestSelection, TestCaseResult
from .regression_drafts import ProjectScopedView


SHA = r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$"


class SelectionRequest(serializers.Serializer):
    base_commit = serializers.RegexField(SHA)
    head_commit = serializers.RegexField(SHA)
    environment = serializers.CharField(max_length=120)
    changed_files = serializers.ListField(child=serializers.CharField(max_length=500), min_length=1, max_length=500)
    test_map = serializers.DictField(child=serializers.ListField(
        child=serializers.CharField(max_length=700), min_length=1, max_length=100))

    def validate_changed_files(self, paths):
        if any(path.startswith("/") or "\\" in path or any(part in ("", ".", "..") for part in path.split("/")) for path in paths):
            raise serializers.ValidationError("Changed paths must be normalized repository relative paths.")
        if len(set(paths)) != len(paths):
            raise serializers.ValidationError("Changed paths must be unique.")
        return paths

    def validate_test_map(self, mapping):
        if len(mapping) > 500:
            raise serializers.ValidationError("Supply at most 500 path mappings.")
        for pattern, test_ids in mapping.items():
            if (not pattern or pattern.startswith("/") or "\\" in pattern
                    or any(part in (".", "..") for part in pattern.split("/"))):
                raise serializers.ValidationError("Mapping patterns must use safe repository relative paths.")
            if len(set(test_ids)) != len(test_ids):
                raise serializers.ValidationError("Test IDs must be unique within each mapping.")
        return mapping

    def validate(self, data):
        if data["base_commit"].lower() == data["head_commit"].lower():
            raise serializers.ValidationError({"head_commit": "The PR head and base revisions must differ."})
        return data


def selection_payload(selection):
    since = timezone.now() - timedelta(days=30)
    results = TestCaseResult.objects.filter(
        run__project=selection.project, run__dirty=False, run__environment=selection.environment,
        test_id__in=selection.selected_test_ids, run__created_at__gte=since,
    ).values("test_id").annotate(
        failures=Count("id", filter=Q(outcome="failed")),
        duration_ms=Avg("duration_ms", filter=Q(run__attempt=1)), samples=Count("id"),
    )
    stats = {row["test_id"]: row for row in results}
    selected = []
    for test_id in selection.selected_test_ids:
        stat = stats.get(test_id, {})
        selected.append({
            "test_id": test_id,
            "recent_failures": stat.get("failures", 0),
            "historical_samples": stat.get("samples", 0),
            "estimated_duration_ms": stat.get("duration_ms") or 0,
            "reason": selection.rationale[test_id],
        })
    actual = list(TestCaseResult.objects.filter(
        run__project=selection.project, run__commit=selection.head_commit,
        run__environment=selection.environment, run__dirty=False,
    ).values("test_id", "outcome", "run_id"))
    executed = {row["test_id"] for row in actual}
    failures = [row for row in actual if row["outcome"] == "failed"]
    missed = sorted({row["test_id"] for row in failures} - set(selection.selected_test_ids))
    missed_details = []
    for test_id in missed:
        run_id = next(row["run_id"] for row in failures if row["test_id"] == test_id)
        missed_details.append({"test_id": test_id, "run_id": run_id})
    selected_duration = sum(item["estimated_duration_ms"] for item in selected)
    total_duration = TestCaseResult.objects.filter(
        run__project=selection.project, run__dirty=False, run__environment=selection.environment,
        run__created_at__gte=since, run__attempt=1,
    ).values("test_id").annotate(duration=Avg("duration_ms")).aggregate(total=Sum("duration"))["total"] or 0
    if executed:
        evaluation = {
            "tests_observed": len(executed), "failed_tests": len({row["test_id"] for row in failures}),
            "missed_failures": missed_details, "missed_failure_count": len(missed_details),
            "predicted_tests_observed": len(executed & set(selection.selected_test_ids)),
            "estimated_runtime_saved_percent": round(max(0, total_duration - selected_duration) * 100 / total_duration) if total_duration else None,
        }
    else:
        evaluation = None
    return {
        "id": selection.pk, "base_commit": selection.base_commit, "head_commit": selection.head_commit,
        "environment": selection.environment, "changed_files": selection.changed_files,
        "full_suite_required": selection.full_suite_required, "selected_tests": selected,
        "explanation": selection.explanation or "", "created_at": selection.created_at,
        "evaluation": evaluation,
    }


class PullRequestTestSelectionView(ProjectScopedView):
    def get(self, request, **kwargs):
        selections = self.project.test_selections.all()[:50]
        return Response([selection_payload(item) for item in selections])

    def post(self, request, **kwargs):
        form = SelectionRequest(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        available = set(TestCaseResult.objects.filter(run__project=self.project).values_list("test_id", flat=True).distinct())
        unknown = sorted({test_id for ids in data["test_map"].values() for test_id in ids} - available)
        if unknown:
            raise serializers.ValidationError({"test_map": f"These IDs have no imported JUnit history: {', '.join(unknown[:10])}"})

        selected_ids = set()
        rationale = {}
        unmatched = []
        for changed_path in data["changed_files"]:
            matches = [(pattern, test_id) for pattern, ids in data["test_map"].items()
                       if fnmatch.fnmatchcase(changed_path, pattern) for test_id in ids]
            if not matches:
                unmatched.append(changed_path)
                continue
            for pattern, test_id in matches:
                selected_ids.add(test_id)
                rationale.setdefault(test_id, set()).add(f"Explicit test mapping {pattern} matched {changed_path}.")

        since = timezone.now() - timedelta(days=30)
        failures = dict(TestCaseResult.objects.filter(
            run__project=self.project, run__dirty=False, run__environment=data["environment"],
            run__created_at__gte=since, outcome="failed", test_id__in=selected_ids,
        ).values("test_id").annotate(total=Count("id")).values_list("test_id", "total"))
        for test_id, count in failures.items():
            rationale[test_id].add(f"Failed {count} time{'' if count == 1 else 's'} in this environment in the last 30 days.")

        ordered = sorted(selected_ids, key=lambda test_id: (-failures.get(test_id, 0), test_id))
        rationale = {test_id: sorted(rationale[test_id]) for test_id in ordered}
        full_suite_required = bool(unmatched or not ordered)
        baseline_explanation = build_pr_selection_explanation(
            selected_count=len(ordered),
            full_suite_required=full_suite_required,
            unmatched_paths=unmatched,
            recent_failure_count=sum(failures.values()),
        )
        try:
            with transaction.atomic():
                selection, created = PullRequestTestSelection.objects.get_or_create(
                    project=self.project, head_commit=data["head_commit"].lower(), environment=data["environment"],
                    defaults={
                        "base_commit": data["base_commit"].lower(), "changed_files": data["changed_files"],
                        "mapping": data["test_map"], "selected_test_ids": ordered,
                        "full_suite_required": full_suite_required, "rationale": rationale,
                        "explanation": baseline_explanation,
                    },
                )
                if not created and (selection.base_commit != data["base_commit"].lower()
                                    or selection.changed_files != data["changed_files"]
                                    or selection.mapping != data["test_map"]):
                    return Response({"detail": "A different test selection already exists for this revision and environment."}, status=409)
        except IntegrityError:
            selection = get_object_or_404(self.project.test_selections, head_commit=data["head_commit"].lower(), environment=data["environment"])
            created = False
        payload = selection_payload(selection)
        return Response(payload, status=201 if created else 200)
