from django.contrib import admin

from .models import ExecutionDecision


@admin.register(ExecutionDecision)
class ExecutionDecisionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "project",
        "run",
        "decision",
        "policy_rule_id",
        "attempt_number",
        "max_attempts",
        "model_available",
        "created_at",
    )
    list_filter = ("decision", "engine_mode", "model_available", "safety_status")
    readonly_fields = ("created_at",)
