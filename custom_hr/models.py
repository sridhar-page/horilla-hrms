import re

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from employee.models import Employee

AADHAAR_RE = re.compile(r"^\d{12}$")
PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


class EmployeePersonalExtra(models.Model):
    """Additional personal details for an employee beyond core Employee fields."""

    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name="custom_personal_extra",
        verbose_name=_("Employee"),
    )
    nationality = models.CharField(
        max_length=100, null=True, blank=True, verbose_name=_("Nationality")
    )
    father_name = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("Father's Name")
    )

    class Meta:
        verbose_name = _("Employee Personal Extra")
        verbose_name_plural = _("Employee Personal Extras")

    def __str__(self) -> str:
        return f"{self.employee} - Personal Extra"


class EmployeeStatutory(models.Model):
    """Statutory details (Insurance, PF, UAN) linked to an employee."""

    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name="custom_statutory",
        verbose_name=_("Employee"),
    )
    insurance = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("Insurance")
    )
    pf_number = models.CharField(
        max_length=100, null=True, blank=True, verbose_name=_("PF")
    )
    uan_number = models.CharField(
        max_length=50, null=True, blank=True, verbose_name=_("UAN")
    )

    class Meta:
        verbose_name = _("Employee Statutory Detail")
        verbose_name_plural = _("Employee Statutory Details")

    def __str__(self) -> str:
        return f"{self.employee} - Statutory"


class EmployeeEducation(models.Model):
    """Structured education and certifications summary for an employee."""

    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name="custom_education",
        verbose_name=_("Employee"),
    )
    school = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("School")
    )
    secondary_school = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Secondary School")
    )
    ug = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("UG")
    )
    pg = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("PG")
    )
    certifications = models.TextField(
        null=True, blank=True, verbose_name=_("Certifications")
    )

    class Meta:
        verbose_name = _("Employee Education")
        verbose_name_plural = _("Employee Education Records")

    def __str__(self) -> str:
        return f"{self.employee} - Education"


class EmployeeIdProof(models.Model):
    """Government ID proofs (Aadhaar, PAN, and Passport) for an employee."""

    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name="custom_id_proof",
        verbose_name=_("Employee"),
    )
    aadhaar_number = models.CharField(
        max_length=20, null=True, blank=True, verbose_name=_("Aadhaar")
    )
    pan_number = models.CharField(
        max_length=20, null=True, blank=True, verbose_name=_("PAN")
    )
    passport_number = models.CharField(
        max_length=50, null=True, blank=True, verbose_name=_("Passport Number")
    )
    passport_first_name = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("First Name")
    )
    passport_last_name = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("Last Name")
    )
    passport_nationality = models.CharField(
        max_length=100, null=True, blank=True, verbose_name=_("Nationality")
    )
    passport_dob = models.DateField(
        null=True, blank=True, verbose_name=_("DOB")
    )
    passport_place_of_birth = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("Place of Birth")
    )
    passport_place_of_issue = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("Place of Issue")
    )
    passport_date_of_issue = models.DateField(
        null=True, blank=True, verbose_name=_("Date of Issue")
    )
    passport_date_of_expiry = models.DateField(
        null=True, blank=True, verbose_name=_("Date of Expiry")
    )

    class Meta:
        verbose_name = _("Employee ID Proof")
        verbose_name_plural = _("Employee ID Proofs")

    def __str__(self) -> str:
        return f"{self.employee} - ID Proof"

    def clean(self):
        errors = {}
        if self.aadhaar_number:
            normalized = re.sub(r"[\s-]+", "", self.aadhaar_number.strip())
            if not AADHAAR_RE.match(normalized):
                errors["aadhaar_number"] = _(
                    "Aadhaar number must contain exactly 12 digits."
                )
            else:
                self.aadhaar_number = normalized

        if self.pan_number:
            normalized_pan = self.pan_number.strip().upper()
            if not PAN_RE.match(normalized_pan):
                errors["pan_number"] = _(
                    "PAN must follow the 10-character format (e.g. ABCDE1234F)."
                )
            else:
                self.pan_number = normalized_pan

        if (
            self.passport_date_of_issue
            and self.passport_date_of_expiry
            and self.passport_date_of_expiry <= self.passport_date_of_issue
        ):
            errors["passport_date_of_expiry"] = _(
                "Passport Date of Expiry must be after Date of Issue."
            )

        if errors:
            raise ValidationError(errors)


class EmployeeEmploymentExtra(models.Model):
    """Extended employment, experience, compensation, and client assignment details."""

    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name="custom_employment_extra",
        verbose_name=_("Employee"),
    )
    total_experience = models.CharField(
        max_length=50, null=True, blank=True, verbose_name=_("Total Exp")
    )
    previous_employment = models.TextField(
        null=True, blank=True, verbose_name=_("Previous Employment")
    )
    t24_experience = models.CharField(
        max_length=50, null=True, blank=True, verbose_name=_("T24 Exp")
    )
    exp_in_page = models.CharField(
        max_length=50, null=True, blank=True, verbose_name=_("Exp. In Page")
    )
    current_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name=_("Current Salary"),
    )
    previous_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name=_("Previous Salary"),
    )
    client_name = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("Client")
    )
    client_location = models.CharField(
        max_length=150, null=True, blank=True, verbose_name=_("Client Location")
    )
    project_duration = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name=_("Duration of the Project"),
    )

    class Meta:
        verbose_name = _("Employee Employment Extra")
        verbose_name_plural = _("Employee Employment Extras")

    def __str__(self) -> str:
        return f"{self.employee} - Employment Extra"


def get_employee_extensions(employee):
    """Return existing custom extension instances (or None) without mutating DB."""
    if not employee or not getattr(employee, "pk", None):
        return {
            "personal_extra": None,
            "statutory": None,
            "education": None,
            "id_proof": None,
            "employment_extra": None,
        }
    return {
        "personal_extra": EmployeePersonalExtra.objects.filter(employee=employee).first(),
        "statutory": EmployeeStatutory.objects.filter(employee=employee).first(),
        "education": EmployeeEducation.objects.filter(employee=employee).first(),
        "id_proof": EmployeeIdProof.objects.filter(employee=employee).first(),
        "employment_extra": EmployeeEmploymentExtra.objects.filter(employee=employee).first(),
    }
