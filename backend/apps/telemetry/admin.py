from django.contrib import admin

from .models import (
    BaselineComparison,
    ExecutionTelemetrySummary,
    ObservationWindowRecord,
    StructuredLogEvent,
    TelemetryBaseline,
    TelemetryDatasetExport,
    TelemetryObservation,
)

admin.site.register(TelemetryObservation)
admin.site.register(ObservationWindowRecord)
admin.site.register(ExecutionTelemetrySummary)
admin.site.register(TelemetryBaseline)
admin.site.register(BaselineComparison)
admin.site.register(StructuredLogEvent)
admin.site.register(TelemetryDatasetExport)
