from django.urls import path

from .views import (
    LabBreakpointView,
    LabCampaignRunView,
    LabDatasetExportView,
    LabDatasetsView,
    LabDatasetValidateView,
    LabScenariosView,
)

urlpatterns = [
    path("scenarios/", LabScenariosView.as_view(), name="lab_scenarios"),
    path("breakpoint/", LabBreakpointView.as_view(), name="lab_breakpoint"),
    path("campaigns/", LabCampaignRunView.as_view(), name="lab_campaigns"),
    path("datasets/", LabDatasetsView.as_view(), name="lab_datasets"),
    path("datasets/<int:dataset_id>/validate/", LabDatasetValidateView.as_view(), name="lab_dataset_validate"),
    path("datasets/<int:dataset_id>/export/", LabDatasetExportView.as_view(), name="lab_dataset_export"),
]
