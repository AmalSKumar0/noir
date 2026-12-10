from django.urls import path

from .views import IntelligenceDecisionListView, IntelligenceEngineStatusView

urlpatterns = [
    path("status/", IntelligenceEngineStatusView.as_view(), name="intelligence_status"),
    path("decisions/", IntelligenceDecisionListView.as_view(), name="intelligence_decisions"),
]
