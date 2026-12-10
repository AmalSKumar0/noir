from django.urls import path

from .views import (
    CampaignTelemetryView,
    ObservationWindowsListView,
    RunFeaturesView,
    RunTelemetryDetailView,
    StructuredLogsListView,
    TelemetryBaselineView,
    TelemetryDatasetExportView,
    TelemetryIngestView,
    TelemetryQualityView,
)

urlpatterns = [
    path("ingest/", TelemetryIngestView.as_view(), name="telemetry_ingest"),
    path("runs/<int:run_id>/", RunTelemetryDetailView.as_view(), name="telemetry_run_detail"),
    path("campaigns/<int:campaign_id>/", CampaignTelemetryView.as_view(), name="telemetry_campaign_detail"),
    path("windows/", ObservationWindowsListView.as_view(), name="telemetry_windows"),
    path("baselines/", TelemetryBaselineView.as_view(), name="telemetry_baselines"),
    path("logs/", StructuredLogsListView.as_view(), name="telemetry_logs"),
    path("quality/", TelemetryQualityView.as_view(), name="telemetry_quality"),
    path("features/<int:run_id>/", RunFeaturesView.as_view(), name="telemetry_run_features"),
    path("datasets/export/", TelemetryDatasetExportView.as_view(), name="telemetry_dataset_export"),
]
