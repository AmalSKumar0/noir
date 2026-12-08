from django.db import migrations, models
from django.db.models.deletion import CASCADE


class Migration(migrations.Migration):
    dependencies = [("projects", "0009_regression_execution")]
    operations = [
        migrations.CreateModel(name="TestRequirement", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("text", models.TextField()), ("behaviors", models.JSONField()), ("revision", models.PositiveIntegerField(default=1)),
            ("project", models.ForeignKey(on_delete=CASCADE, related_name="test_requirements", to="projects.project")),
        ]),
        migrations.AddField(model_name="regressiontestdraft", name="requirement",
                            field=models.ForeignKey(null=True, on_delete=CASCADE, related_name="test_drafts", to="projects.testrequirement")),
        migrations.AlterField(model_name="regressiontestdraft", name="fault",
                              field=models.ForeignKey(null=True, on_delete=CASCADE, related_name="test_drafts", to="projects.faultinjection")),
        migrations.AddConstraint(model_name="regressiontestdraft", constraint=models.UniqueConstraint(
            fields=("requirement", "criterion_index"), name="unique_requirement_test_draft")),
        migrations.AddConstraint(model_name="regressiontestdraft", constraint=models.CheckConstraint(
            condition=models.Q(fault__isnull=True, requirement__isnull=False) | models.Q(fault__isnull=False, requirement__isnull=True),
            name="one_test_draft_source")),
    ]
