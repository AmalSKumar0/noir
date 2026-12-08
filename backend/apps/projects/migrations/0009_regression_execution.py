from django.db import migrations, models
from django.db.models.deletion import CASCADE


class Migration(migrations.Migration):
    dependencies = [("projects", "0008_regressiontestdraft")]
    operations = [
        migrations.CreateModel(name="ApprovedRegressionTest", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("revision", models.PositiveIntegerField()), ("source", models.TextField()),
            ("digest", models.CharField(max_length=64)), ("snapshot", models.JSONField()),
            ("draft", models.ForeignKey(on_delete=CASCADE, related_name="approvals", to="projects.regressiontestdraft")),
        ], options={"constraints": [models.UniqueConstraint(fields=("draft", "revision"), name="unique_approved_revision")]}),
        migrations.CreateModel(name="RegressionExecution", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("request_id", models.UUIDField(unique=True)), ("commit", models.CharField(max_length=64)),
            ("dirty", models.BooleanField()),
            ("approval", models.ForeignKey(on_delete=CASCADE, related_name="executions", to="projects.approvedregressiontest")),
            ("run", models.OneToOneField(on_delete=CASCADE, to="projects.testrun")),
        ]),
    ]
