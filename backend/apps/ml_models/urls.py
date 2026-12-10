from django.urls import path

from .views import (
    AdaptiveEvaluateView,
    AdaptivePoliciesView,
    AdaptiveSimulateView,
    AnomalyEventActionView,
    AnomalyListAssessView,
    ModelCompareView,
    ModelDetailView,
    ModelListView,
    ModelMonitoringView,
    ModelPredictView,
    ModelRollbackView,
    ModelTrainView,
    ModelTransitionView,
)

urlpatterns = [
    path("models/", ModelListView.as_view(), name="ml_models_list"),
    path("models/train/", ModelTrainView.as_view(), name="ml_models_train"),
    path("models/compare/", ModelCompareView.as_view(), name="ml_models_compare"),
    path("models/rollback/", ModelRollbackView.as_view(), name="ml_models_rollback"),
    path("models/predict/", ModelPredictView.as_view(), name="ml_models_predict"),
    path("models/<int:model_id>/", ModelDetailView.as_view(), name="ml_models_detail"),
    path("models/<int:model_id>/transition/", ModelTransitionView.as_view(), name="ml_models_transition"),
    path("models/<int:model_id>/monitor/", ModelMonitoringView.as_view(), name="ml_models_monitor"),
    path("policies/", AdaptivePoliciesView.as_view(), name="ml_adaptive_policies"),
    path("policies/simulate/", AdaptiveSimulateView.as_view(), name="ml_adaptive_simulate"),
    path("policies/evaluate/", AdaptiveEvaluateView.as_view(), name="ml_adaptive_evaluate"),
    path("anomalies/", AnomalyListAssessView.as_view(), name="ml_anomalies"),
    path("anomalies/<int:event_id>/action/", AnomalyEventActionView.as_view(), name="ml_anomaly_action"),
]
