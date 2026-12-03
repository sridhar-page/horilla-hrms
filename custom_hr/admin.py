from django.contrib import admin

from custom_hr.models import (
    EmployeeEducation,
    EmployeeEmploymentExtra,
    EmployeeIdProof,
    EmployeePersonalExtra,
    EmployeeStatutory,
)

for model in (
    EmployeePersonalExtra,
    EmployeeStatutory,
    EmployeeEducation,
    EmployeeIdProof,
    EmployeeEmploymentExtra,
):
    admin.site.register(model)
