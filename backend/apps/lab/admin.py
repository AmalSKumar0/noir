from django.contrib import admin

from .models import LabDatasetVersion, LabExperimentRun

admin.site.register(LabExperimentRun)
admin.site.register(LabDatasetVersion)
