from datetime import date
from decimal import Decimal
import importlib

from django.apps import apps
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from custom_hr.models import (
    EmployeeEducation,
    EmployeeEmploymentExtra,
    EmployeeIdProof,
    EmployeePersonalExtra,
    EmployeeStatutory,
    get_employee_extensions,
)
from employee.models import Employee, EmployeeWorkInformation
from horilla.testkit import make_company, make_employee, make_user
from leave.models import LeaveType

_seed_migration = importlib.import_module("custom_hr.migrations.0002_seed_leave_types")


class CustomHrExtensionTests(TestCase):
    def setUp(self):
        self.company = make_company("Page Solutions Test Co")
        self.admin_user = make_user("hradmin", is_superuser=True)
        self.admin_emp = make_employee(
            company=self.company,
            email="hradmin@test.horilla",
            user=self.admin_user,
        )
        Employee.objects.filter(pk=self.admin_emp.pk).update(badge_id="EMP100")

        self.emp_user = make_user("aarav")
        self.employee = make_employee(
            company=self.company,
            email="aarav@test.horilla",
            user=self.emp_user,
            first_name="Aarav",
            last_name="Sharma",
        )
        Employee.objects.filter(pk=self.employee.pk).update(badge_id="EMP101")
        self.employee.refresh_from_db()

        self.manager_user = make_user("manager1")
        self.manager = make_employee(
            company=self.company,
            email="manager1@test.horilla",
            user=self.manager_user,
        )
        Employee.objects.filter(pk=self.manager.pk).update(badge_id="EMP102")
        EmployeeWorkInformation.objects.filter(employee_id=self.employee).update(
            reporting_manager_id=self.manager
        )

        self.other_user = make_user("stranger")
        self.other_employee = make_employee(
            company=self.company,
            email="stranger@test.horilla",
            user=self.other_user,
        )
        Employee.objects.filter(pk=self.other_employee.pk).update(badge_id="EMP103")

    def test_existing_employee_without_extensions_has_safe_defaults(self):
        exts = get_employee_extensions(self.employee)
        self.assertEqual(
            exts,
            {
                "personal_extra": None,
                "statutory": None,
                "education": None,
                "id_proof": None,
                "employment_extra": None,
            },
        )

    def test_id_proof_validation(self):
        bad_aadhaar = EmployeeIdProof(
            employee=self.employee, aadhaar_number="12345"
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_aadhaar.full_clean()
        self.assertIn("aadhaar_number", ctx.exception.message_dict)

        bad_pan = EmployeeIdProof(
            employee=self.employee, pan_number="INVALID"
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_pan.full_clean()
        self.assertIn("pan_number", ctx.exception.message_dict)

        bad_passport_dates = EmployeeIdProof(
            employee=self.employee,
            passport_date_of_issue=date(2025, 1, 10),
            passport_date_of_expiry=date(2024, 1, 10),
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_passport_dates.full_clean()
        self.assertIn("passport_date_of_expiry", ctx.exception.message_dict)

        valid_proof = EmployeeIdProof(
            employee=self.employee,
            aadhaar_number="1234 5678 9012",
            pan_number="abcde1234f",
            passport_date_of_issue=date(2022, 1, 1),
            passport_date_of_expiry=date(2032, 1, 1),
        )
        valid_proof.full_clean()
        self.assertEqual(valid_proof.aadhaar_number, "123456789012")
        self.assertEqual(valid_proof.pan_number, "ABCDE1234F")

    def test_employee_id_label_and_update_all_tabs(self):
        self.client.force_login(self.admin_user)
        url = reverse("employee-view-update", kwargs={"obj_id": self.employee.pk})

        # GET renders Employee ID label and existing employee without extension rows
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Employee ID")
        self.assertContains(resp, "Education & ID Proof")
        self.assertContains(resp, "Statutory")

        # Save personal + personal_extra + statutory
        resp = self.client.post(
            url,
            {
                "form": "personal",
                "badge_id": "EMP101",
                "employee_first_name": "Aarav",
                "employee_last_name": "Sharma",
                "email": "aarav@test.horilla",
                "phone": self.employee.phone,
                "gender": "male",
                "personal_extra-nationality": "Indian",
                "personal_extra-father_name": "Rajesh Sharma",
                "statutory-insurance": "HDFC Ergo 9988",
                "statutory-pf_number": "PF/BLR/12345",
                "statutory-uan_number": "100200300400",
            },
        )
        self.assertEqual(resp.status_code, 200)
        personal_extra = EmployeePersonalExtra.objects.get(employee=self.employee)
        statutory = EmployeeStatutory.objects.get(employee=self.employee)
        self.assertEqual(personal_extra.nationality, "Indian")
        self.assertEqual(personal_extra.father_name, "Rajesh Sharma")
        self.assertEqual(statutory.pf_number, "PF/BLR/12345")
        self.assertEqual(statutory.uan_number, "100200300400")

        # Save education & id_proof tab
        resp = self.client.post(
            url,
            {
                "form": "education_id",
                "education-school": "National Public School",
                "education-secondary_school": "NPS PU College",
                "education-ug": "B.E. Computer Science",
                "education-pg": "M.Tech",
                "education-certifications": "AWS Solutions Architect, Temenos T24",
                "id_proof-aadhaar_number": "123456789012",
                "id_proof-pan_number": "ABCDE1234F",
                "id_proof-passport_number": "Z1234567",
                "id_proof-passport_first_name": "Aarav",
                "id_proof-passport_last_name": "Sharma",
                "id_proof-passport_nationality": "Indian",
                "id_proof-passport_dob": "1994-05-15",
                "id_proof-passport_place_of_birth": "Bengaluru",
                "id_proof-passport_place_of_issue": "Bengaluru",
                "id_proof-passport_date_of_issue": "2020-01-10",
                "id_proof-passport_date_of_expiry": "2030-01-09",
            },
        )
        self.assertEqual(resp.status_code, 200)
        edu = EmployeeEducation.objects.get(employee=self.employee)
        proof = EmployeeIdProof.objects.get(employee=self.employee)
        self.assertEqual(edu.ug, "B.E. Computer Science")
        self.assertEqual(proof.pan_number, "ABCDE1234F")
        self.assertEqual(proof.passport_place_of_birth, "Bengaluru")

        # Save work / employment tab
        resp = self.client.post(
            url,
            {
                "form": "work",
                "date_joining": "2023-04-01",
                "location": "Bengaluru",
                "email": "aarav.work@test.horilla",
                "employment_extra-total_experience": "7.5 years",
                "employment_extra-previous_employment": "Infosys Ltd",
                "employment_extra-t24_experience": "4 years",
                "employment_extra-exp_in_page": "2.5 years",
                "employment_extra-current_salary": "180000.00",
                "employment_extra-previous_salary": "140000.00",
                "employment_extra-client_name": "ABC Bank",
                "employment_extra-client_location": "London",
                "employment_extra-project_duration": "18 months",
            },
        )
        self.assertEqual(resp.status_code, 200)
        emp_extra = EmployeeEmploymentExtra.objects.get(employee=self.employee)
        self.assertEqual(emp_extra.t24_experience, "4 years")
        self.assertEqual(emp_extra.exp_in_page, "2.5 years")
        self.assertEqual(emp_extra.current_salary, Decimal("180000.00"))
        self.assertEqual(emp_extra.client_name, "ABC Bank")

        # Backward-compatible personal POST without extension fields still succeeds
        resp = self.client.post(
            url,
            {
                "form": "personal",
                "badge_id": "EMP101",
                "employee_first_name": "Aarav",
                "employee_last_name": "Sharma",
                "email": "aarav@test.horilla",
                "phone": self.employee.phone,
                "gender": "male",
            },
        )
        self.assertEqual(resp.status_code, 200)

    def test_about_tab_sensitive_visibility(self):
        EmployeeStatutory.objects.create(
            employee=self.employee,
            insurance="ICICI-777",
            pf_number="PF-777",
            uan_number="UAN-777",
        )
        EmployeeIdProof.objects.create(
            employee=self.employee,
            aadhaar_number="123456789012",
            pan_number="ABCDE1234F",
        )
        EmployeeEmploymentExtra.objects.create(
            employee=self.employee,
            current_salary=Decimal("150000.00"),
            previous_salary=Decimal("120000.00"),
            client_name="Global FinCorp",
        )

        about_url = reverse("about-tab", kwargs={"pk": self.employee.pk})

        # Owner employee can view their own sensitive details
        self.client.force_login(self.emp_user)
        resp = self.client.get(about_url, HTTP_HX_REQUEST="true")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "UAN-777")
        self.assertContains(resp, "ABCDE1234F")
        self.assertContains(resp, "150000.00")

        # Reporting manager without view_employee sees non-sensitive info, not IDs/salary
        self.client.force_login(self.manager_user)
        resp = self.client.get(about_url, HTTP_HX_REQUEST="true")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Global FinCorp")
        self.assertNotContains(resp, "UAN-777")
        self.assertNotContains(resp, "ABCDE1234F")
        self.assertNotContains(resp, "150000.00")

        # Unrelated employee without view_employee is denied completely
        self.client.force_login(self.other_user)
        resp = self.client.get(about_url, HTTP_HX_REQUEST="true")
        self.assertTemplateUsed(resp, "no_perm.html")
        self.assertNotContains(resp, "UAN-777")
        self.assertNotContains(resp, "ABCDE1234F")
        self.assertNotContains(resp, "150000.00")

    def test_default_leave_types_seeded_idempotently(self):
        for name in ("Casual Leave", "Sick Leave", "Privilege Leave"):
            self.assertTrue(
                LeaveType.objects.filter(name__iexact=name).exists(),
                f"Expected seeded LeaveType '{name}'",
            )

        # Running seed again does not duplicate existing leave types
        initial_count = LeaveType.objects.count()
        _seed_migration.seed_default_leave_types(apps, None)
        self.assertEqual(LeaveType.objects.count(), initial_count)

    def test_apply_secure_defaults_plain_http_vs_https(self):
        import os
        from unittest.mock import patch

        import environ

        from horilla.settings.security import apply_secure_defaults

        env = environ.Env()
        with patch.dict(os.environ, {"SECURE_SSL_REDIRECT": "0"}, clear=True):
            plain_http = apply_secure_defaults(env, debug=False)
        self.assertFalse(plain_http["SESSION_COOKIE_SECURE"])
        self.assertFalse(plain_http["CSRF_COOKIE_SECURE"])
        self.assertFalse(plain_http["SECURE_SSL_REDIRECT"])

        with patch.dict(os.environ, {"SECURE_SSL_REDIRECT": "1"}, clear=True):
            https_cfg = apply_secure_defaults(env, debug=False)
        self.assertTrue(https_cfg["SESSION_COOKIE_SECURE"])
        self.assertTrue(https_cfg["CSRF_COOKIE_SECURE"])
        self.assertTrue(https_cfg["SECURE_SSL_REDIRECT"])
