from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("projects", "0007_alter_faultinjection_status_faultinjectionlog")]
    operations = [
        migrations.CreateModel(
            name="RegressionTestDraft",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("criterion_index", models.PositiveIntegerField()),
                ("evidence", models.JSONField()),
                ("content", models.JSONField()),
                ("revision", models.PositiveIntegerField(default=1)),
                ("fault", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="test_drafts", to="projects.faultinjection")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("fault", "criterion_index"), name="unique_fault_test_draft")]},
        ),
    ]
