"""Install / migrate entry points (idempotent)."""

import frappe

from salam_recruitment.setup.custom_fields import make_custom_fields
from salam_recruitment.setup.workflow import ensure_roles, remove_old_workflow


def _setup():
    make_custom_fields()
    ensure_roles()
    remove_old_workflow()  # clean up the obsolete linear workflow if present


def after_install():
    _setup()
    frappe.logger().info("salam_recruitment: after_install complete")


def after_migrate():
    _setup()
