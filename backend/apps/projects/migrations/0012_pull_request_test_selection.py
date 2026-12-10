from django.db import migrations, models
from django.db.models.deletion import CASCADE


class Migration(migrations.Migration):
    dependencies = [("projects", "0011_test_case_history")]
    operations = [
        migrations.CreateModel(
            name="PullRequestTestSelection",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("base_commit", models.CharField(max_length=64)),
                ("head_commit", models.CharField(max_length=64)),
                ("environment", models.CharField(max_length=120)),
                ("changed_files", models.JSONField()),
                ("mapping", models.JSONField()),
                ("selected_test_ids", models.JSONField()),
                ("full_suite_required", models.BooleanField(default=False)),
                ("rationale", models.JSONField()),
                ("explanation", models.CharField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("project", models.ForeignKey(on_delete=CASCADE, related_name="test_selections", to="projects.project")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="pullrequesttestselection",
            constraint=models.UniqueConstraint(fields=("project", "head_commit", "environment"), name="unique_pr_test_selection"),
        ),
    ]
