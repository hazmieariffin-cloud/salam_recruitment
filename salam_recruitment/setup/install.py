"""Install / migrate entry points.

Both hooks are idempotent so they can run repeatedly:
- after_install: first `bench install-app salam_recruitment`
- after_migrate: every `bench migrate`, so fields/workflow survive upgrades
"""

import frappe

from salam_recruitment.setup.custom_fields import make_custom_fields
from salam_recruitment.setup.workflow import make_workflow


def _setup():
    make_custom_fields()
    make_workflow()


def after_install():
    _setup()
    frappe.logger().info("salam_recruitment: after_install complete")


def after_migrate():
    _setup()
