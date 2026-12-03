from django import forms
from django.utils.translation import gettext_lazy as _

from custom_hr.models import (
    EmployeeEducation,
    EmployeeEmploymentExtra,
    EmployeeIdProof,
    EmployeePersonalExtra,
    EmployeeStatutory,
    get_employee_extensions,
)

_INPUT_CLASS = (
    "emp-input w-full h-9 px-3 text-xs border border-secondary-200 "
    "rounded-md bg-white text-dark-500"
)
_TEXTAREA_CLASS = (
    "emp-input w-full px-3 py-2 text-xs border border-secondary-200 "
    "rounded-md bg-white text-dark-500 resize-y"
)


class _BaseExtensionForm(forms.ModelForm):
    """Shared styling and optional-row behavior for OneToOne employee extensions."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            existing_cls = field.widget.attrs.get("class", "")
            base_cls = (
                _TEXTAREA_CLASS
                if isinstance(field.widget, forms.Textarea)
                else _INPUT_CLASS
            )
            if base_cls not in existing_cls:
                field.widget.attrs["class"] = f"{existing_cls} {base_cls}".strip()
            if not field.widget.attrs.get("placeholder") and field.label:
                field.widget.attrs["placeholder"] = field.label


class EmployeePersonalExtraForm(_BaseExtensionForm):
    default_prefix = "personal_extra"

    class Meta:
        model = EmployeePersonalExtra
        exclude = ("employee",)

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("prefix", self.default_prefix)
        super().__init__(*args, **kwargs)


class EmployeeStatutoryForm(_BaseExtensionForm):
    default_prefix = "statutory"

    class Meta:
        model = EmployeeStatutory
        exclude = ("employee",)

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("prefix", self.default_prefix)
        super().__init__(*args, **kwargs)


class EmployeeEducationForm(_BaseExtensionForm):
    default_prefix = "education"

    class Meta:
        model = EmployeeEducation
        exclude = ("employee",)
        widgets = {
            "certifications": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("prefix", self.default_prefix)
        super().__init__(*args, **kwargs)


class EmployeeIdProofForm(_BaseExtensionForm):
    default_prefix = "id_proof"

    class Meta:
        model = EmployeeIdProof
        exclude = ("employee",)
        widgets = {
            "passport_dob": forms.DateInput(attrs={"type": "date"}),
            "passport_date_of_issue": forms.DateInput(attrs={"type": "date"}),
            "passport_date_of_expiry": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("prefix", self.default_prefix)
        super().__init__(*args, **kwargs)
        self.fields["aadhaar_number"].widget.attrs.setdefault(
            "placeholder", _("12-digit Aadhaar number")
        )
        self.fields["pan_number"].widget.attrs.setdefault(
            "placeholder", _("e.g. ABCDE1234F")
        )


class EmployeeEmploymentExtraForm(_BaseExtensionForm):
    default_prefix = "employment_extra"

    class Meta:
        model = EmployeeEmploymentExtra
        exclude = ("employee",)
        widgets = {
            "previous_employment": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("prefix", self.default_prefix)
        super().__init__(*args, **kwargs)


def save_extension_form(form, employee):
    """
    Save an extension ModelForm for `employee`, skipping DB insertion when
    no row exists yet and all submitted values are empty.
    """
    has_values = any(
        value not in (None, "") for value in form.cleaned_data.values()
    )
    if form.instance.pk is None and not has_values:
        return None
    obj = form.save(commit=False)
    obj.employee = employee
    obj.save()
    return obj


def build_employee_extension_forms(employee, data=None, active_group=None):
    """Instantiate all five extension forms for `employee`, binding only the active group."""
    exts = get_employee_extensions(employee)
    return {
        "personal_extra_form": EmployeePersonalExtraForm(
            data if active_group == "personal" else None,
            instance=exts["personal_extra"],
        ),
        "statutory_form": EmployeeStatutoryForm(
            data if active_group == "personal" else None,
            instance=exts["statutory"],
        ),
        "education_form": EmployeeEducationForm(
            data if active_group == "education_id" else None,
            instance=exts["education"],
        ),
        "id_proof_form": EmployeeIdProofForm(
            data if active_group == "education_id" else None,
            instance=exts["id_proof"],
        ),
        "employment_extra_form": EmployeeEmploymentExtraForm(
            data if active_group == "work" else None,
            instance=exts["employment_extra"],
        ),
    }
