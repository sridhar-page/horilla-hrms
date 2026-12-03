from django.db import migrations


DEFAULT_LEAVE_TYPES = [
    {
        "name": "Casual Leave",
        "payment": "paid",
        "payment_type": "paid",
        "count": 12.0,
        "period_in": "day",
        "limit_leave": True,
        "total_days": 12.0,
        "reset": True,
        "is_encashable": False,
        "reset_based": "yearly",
        "reset_month": "1",
        "reset_day": "1",
        "carryforward_type": "no carryforward",
        "carryforward_max": None,
        "require_approval": "yes",
        "require_attachment": "no",
        "exclude_company_leave": "yes",
        "exclude_holiday": "yes",
        "is_compensatory_leave": False,
        "company_id": None,
        "is_active": True,
    },
    {
        "name": "Sick Leave",
        "payment": "paid",
        "payment_type": "paid",
        "count": 12.0,
        "period_in": "day",
        "limit_leave": True,
        "total_days": 12.0,
        "reset": True,
        "is_encashable": False,
        "reset_based": "yearly",
        "reset_month": "1",
        "reset_day": "1",
        "carryforward_type": "no carryforward",
        "carryforward_max": None,
        "require_approval": "yes",
        "require_attachment": "no",
        "exclude_company_leave": "yes",
        "exclude_holiday": "yes",
        "is_compensatory_leave": False,
        "company_id": None,
        "is_active": True,
    },
    {
        "name": "Privilege Leave",
        "payment": "paid",
        "payment_type": "paid",
        "count": 15.0,
        "period_in": "day",
        "limit_leave": True,
        "total_days": 15.0,
        "reset": True,
        "is_encashable": False,
        "reset_based": "yearly",
        "reset_month": "1",
        "reset_day": "1",
        "carryforward_type": "carryforward",
        "carryforward_max": 30.0,
        "require_approval": "yes",
        "require_attachment": "no",
        "exclude_company_leave": "yes",
        "exclude_holiday": "yes",
        "is_compensatory_leave": False,
        "company_id": None,
        "is_active": True,
    },
]


def seed_default_leave_types(apps, schema_editor):
    LeaveType = apps.get_model("leave", "LeaveType")
    for spec in DEFAULT_LEAVE_TYPES:
        if not LeaveType.objects.filter(name__iexact=spec["name"]).exists():
            LeaveType.objects.create(**spec)


def noop_reverse(apps, schema_editor):
    # Never delete leave types on rollback so existing leave balances/requests stay safe.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("custom_hr", "0001_initial"),
        ("leave", "0012_leavetype_carryforward_expiry_method_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_default_leave_types, noop_reverse),
    ]
