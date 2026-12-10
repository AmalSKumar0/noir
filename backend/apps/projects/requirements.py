from copy import deepcopy

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response

from apps.intelligence.templates import (
    TemplateInputRequired,
    analyze_requirement_text,
    generate_requirement_draft,
)

from .models import TestRequirement
from .regression_drafts import (
    DraftContent,
    DraftSourceView,
    ProjectScopedView,
    TestDraftView,
    redact,
    serialize,
)


class Behavior(serializers.Serializer):
    title = serializers.CharField(max_length=250)
    excerpt = serializers.CharField(max_length=3000)
    questions = serializers.ListField(child=serializers.CharField(max_length=500), max_length=8)


class Analysis(serializers.Serializer):
    behaviors = Behavior(many=True, allow_empty=False, max_length=12)


def detail(requirement):
    return {
        "id": requirement.pk,
        "text": requirement.text,
        "revision": requirement.revision,
        "behaviors": requirement.behaviors,
        "drafts": [serialize(d) for d in requirement.test_drafts.all()],
    }


class RequirementList(ProjectScopedView):
    def get(self, request, **kwargs):
        requirements = self.project.test_requirements.order_by("-id").values("id", "text")
        return Response(list(requirements))

    def post(self, request, **kwargs):
        text = serializers.CharField(max_length=3000).run_validation(request.data.get("text"))
        source = redact(text)
        provided_behaviors = request.data.get("behaviors")
        try:
            behaviors = analyze_requirement_text(source, provided_behaviors=provided_behaviors)
        except TemplateInputRequired as exc:
            return Response(
                {
                    "code": exc.code,
                    "detail": exc.detail,
                    "supported_templates": exc.supported_templates,
                },
                status=400,
            )

        analysis = Analysis(data={"behaviors": behaviors})
        analysis.is_valid(raise_exception=True)
        return Response(
            detail(TestRequirement.objects.create(project=self.project, text=source, behaviors=behaviors)),
            status=201,
        )


def selected(source, request):
    index = serializers.IntegerField(
        min_value=0, max_value=len(source.behaviors) - 1
    ).run_validation(request.data.get("criterion_index"))
    return index, source.behaviors[index]


class RequirementDetail(DraftSourceView):
    def get(self, request, **kwargs):
        return Response(detail(self.source))

    @transaction.atomic
    def patch(self, request, **kwargs):
        source = get_object_or_404(TestRequirement.objects.select_for_update(), pk=self.source.pk)
        index, behavior = selected(source, request)
        revision = serializers.IntegerField(min_value=1).run_validation(request.data.get("revision"))
        if revision != source.revision or source.test_drafts.filter(criterion_index=index).exists():
            return Response(
                {"detail": "The requirement changed. Reopen it to see the saved decisions."},
                status=409,
            )
        n = len(behavior["questions"])
        answers = serializers.ListField(
            child=serializers.CharField(max_length=1000, allow_blank=True),
            min_length=n,
            max_length=n,
        ).run_validation(request.data.get("answers"))
        behavior["answers"] = [redact(a) for a in answers]
        source.revision += 1
        source.save(update_fields=["behaviors", "revision"])
        return Response(detail(source))


class RequirementDrafts(TestDraftView):
    def post(self, request, **kwargs):
        index, behavior = selected(self.source, request)
        existing = self.source.test_drafts.filter(criterion_index=index).first()
        if existing:
            return Response(serialize(existing))
        snapshot = deepcopy(behavior)
        if any(not answer.strip() for answer in behavior["answers"]):
            raise serializers.ValidationError({"detail": "Answer and save the remaining questions first."})
        evidence = {"requirement_excerpt": behavior["excerpt"], "behavior": behavior["title"]}
        for i, (question, answer) in enumerate(zip(behavior["questions"], behavior["answers"]), 1):
            evidence[f"decision_{i}"] = f"{question} — {answer}"
        try:
            raw_content = generate_requirement_draft(evidence)
        except TemplateInputRequired as exc:
            return Response({"code": exc.code, "detail": exc.detail}, status=400)
        validated = DraftContent(
            data=raw_content,
            context={"evidence": evidence, "expected_ref": "requirement_excerpt"},
        )
        validated.is_valid(raise_exception=True)
        content = validated.validated_data
        with transaction.atomic():
            current = TestRequirement.objects.select_for_update().get(pk=self.source.pk)
            if snapshot != current.behaviors[index]:
                return Response(
                    {"detail": "The answers changed during generation. Reopen and retry."}, status=409
                )
            draft, created = current.test_drafts.get_or_create(
                criterion_index=index,
                defaults={"content": content, "evidence": evidence},
            )
        return Response(serialize(draft), status=201 if created else 200)
