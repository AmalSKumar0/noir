from django.db import migrations, models
from django.db.models.deletion import CASCADE


class Migration(migrations.Migration):
    dependencies = [("projects", "0010_requirement_drafts")]
    operations = [
        migrations.AddField(model_name="testrun", name="commit", field=models.CharField(blank=True, max_length=64)),
        migrations.AddField(model_name="testrun", name="environment", field=models.CharField(blank=True, max_length=120)),
        migrations.AddField(model_name="testrun", name="series", field=models.CharField(blank=True, max_length=160)),
        migrations.AddField(model_name="testrun", name="attempt", field=models.PositiveIntegerField(default=1)),
        migrations.AddField(model_name="testrun", name="report_digest", field=models.CharField(blank=True, max_length=64)),
        migrations.AddField(model_name="testrun", name="dirty", field=models.BooleanField(default=False)),
        migrations.AddConstraint(model_name="testrun", constraint=models.UniqueConstraint(fields=("project","commit","environment","series","attempt"),
            condition=~models.Q(series=""), name="unique_test_attempt")),
        migrations.CreateModel(name="TestCaseResult", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("test_id", models.CharField(max_length=700, db_index=True)), ("outcome", models.CharField(max_length=10)),
            ("message", models.TextField(blank=True)), ("duration_ms", models.PositiveIntegerField(default=0)),
            ("run", models.ForeignKey(on_delete=CASCADE, related_name="cases", to="projects.testrun")),
        ], options={"constraints":[models.UniqueConstraint(fields=("run","test_id"),name="unique_case_per_run")]}),
    ]
