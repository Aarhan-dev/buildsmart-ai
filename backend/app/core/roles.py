"""
Permissions and the roles built from them.

Code checks permissions, never role names, so roles made by an organisation work everywhere.
`org` roles act in every project of the organisation. `project` roles act only in projects the
person is assigned to, with the role they hold there.
"""

PERMISSIONS: dict[str, tuple[str, dict[str, str]]] = {
    "organisation": ("Organisation", {
        "users.view": "See the people in the organisation", "users.manage": "Invite, change and suspend people",
        "settings.manage": "Change organisation settings and roles", "audit.view": "See the activity log"}),
    "projects": ("Projects", {
        "project.create": "Create projects", "project.edit": "Edit project details", "project.delete": "Archive projects",
        "members.manage": "Choose a project's team"}),
    "tasks": ("Tasks and milestones", {
        "tasks.view": "See all tasks", "tasks.create": "Create tasks", "tasks.edit": "Edit tasks and milestones", "tasks.assign": "Assign tasks",
        "tasks.approve": "Accept submitted work", "tasks.delete": "Delete tasks", "tasks.own": "See and update own tasks"}),
    "site": ("Site records", {
        "site.view": "See daily reports and site notes", "site.create": "Write daily reports and site notes", "site.edit": "Edit and close them",
        "site.own": "Read instructions and send requests"}),
    "finance": ("Budgets, expenses and invoices", {
        "finance.view": "See budgets, expenses and invoices", "finance.create": "Record expenses and draft invoices", "finance.edit": "Edit and issue invoices",
        "finance.approve": "Approve expenses", "finance.delete": "Void or delete", "finance.export": "Export financial data", "budget.manage": "Set budgets",
        "payments.manage": "Record payments", "finance.own": "See own contracts, invoices and payments"}),
    "sales": ("Sales", {
        "sales.view": "See leads and quotations", "sales.create": "Add leads and quotations", "sales.edit": "Edit and move leads", "sales.delete": "Delete leads",
        "sales.export": "Export sales data"}),
    "customers": ("Customers", {
        "customers.view": "See customers", "customers.create": "Add customers", "customers.edit": "Edit customers", "customers.delete": "Archive customers"}),
    "contractors": ("Contractors", {
        "contractors.view": "See contractors", "contractors.create": "Add contractors and contracts", "contractors.edit": "Edit them",
        "contractors.delete": "Delete them"}),
    "workforce": ("Workforce", {
        "workforce.view": "See employees", "workforce.create": "Add employees", "workforce.edit": "Edit and assign them", "workforce.delete": "Delete employees",
        "attendance.manage": "Record attendance", "workforce.own": "See own profile, schedule and attendance"}),
    "procurement": ("Materials and purchasing", {
        "procurement.view": "See materials, stock and orders", "procurement.request": "Request materials", "procurement.create": "Manage materials, vendors and orders",
        "procurement.stock": "Receive, move and use stock", "procurement.approve": "Approve requests and orders", "procurement.delete": "Delete and cancel"}),
    "audits": ("Audits", {
        "audits.view": "See audits", "audits.create": "Plan audits", "audits.perform": "Record findings", "audits.verify": "Verify corrective actions",
        "audits.delete": "Cancel audits"}),
    "documents": ("Documents", {
        "documents.view": "See project documents", "documents.upload": "Upload documents", "documents.delete": "Delete documents",
        "documents.commercial": "See contracts, invoices and bills"}),
    "cameras": ("Cameras", {
        "cameras.view": "See cameras and live view", "cameras.manage": "Add and change cameras", "monitoring.run": "Run AI monitoring and analysis"}),
    "violations": ("Safety", {
        "violations.view": "See violations", "violations.report": "Report violations", "violations.comment": "Comment", "violations.review": "Review AI findings",
        "violations.assign": "Assign corrective actions", "violations.resolve": "Resolve", "violations.verify": "Verify and close",
        "inspections.manage": "Schedule inspections", "inspections.perform": "Carry out inspections", "reports.view": "See and export safety reports"}),
    "portal": ("Client portal", {"portal.view": "See progress, shared milestones, shared documents and own invoices"}),
}
ALL = {p for _, actions in PERMISSIONS.values() for p in actions}

# Nobody can hand out one of these without holding it.
SENSITIVE = {"users.manage", "settings.manage", "members.manage", "project.create", "project.delete", "audit.view", "finance.view", "finance.create", "finance.edit",
             "finance.approve", "finance.delete", "finance.export", "budget.manage", "payments.manage", "sales.view", "customers.view", "procurement.approve"}

_OWN = {"tasks.own", "site.own", "finance.own", "workforce.own", "portal.view"}
_STAFF = ALL - _OWN


def _modules(*names):
    return {p for n in names for p in PERMISSIONS[n][1]} - _OWN


_SITE_SAFETY = {"violations.view", "violations.report", "violations.comment", "violations.review", "violations.assign", "violations.resolve",
                "inspections.manage", "inspections.perform", "reports.view", "cameras.view", "cameras.manage", "monitoring.run"}
_READ_SITE = {"tasks.view", "site.view", "documents.view", "violations.view"}

# id -> (label, acts in every project, permissions, what it is for)
SYSTEM_ROLES: dict[str, tuple[str, bool, set[str], str]] = {
    "owner": ("Owner", True, _STAFF, "Everything, including money, people and settings."),
    "admin": ("Administrator", True, _STAFF - {"payments.manage", "finance.approve", "project.delete"},
              "People, projects, settings and all records. Cannot approve expenses or record payments."),
    "project_manager": ("Project manager", False, _SITE_SAFETY | _modules("tasks", "site", "contractors", "audits", "documents") - {"contractors.delete"} | {
        "project.edit", "members.manage", "audit.view", "users.view", "finance.view", "finance.create", "budget.manage", "customers.view", "workforce.view",
        "workforce.create", "workforce.edit", "attendance.manage", "procurement.view", "procurement.request", "procurement.create", "procurement.stock"},
        "Runs assigned projects: team, plan, budget, contractors and site."),
    "finance_manager": ("Finance manager", True, _modules("finance") | {
        "customers.view", "customers.create", "customers.edit", "contractors.view", "procurement.view", "tasks.view", "documents.view", "documents.upload",
        "documents.commercial", "audits.view"}, "Budgets, expenses, invoices and payments."),
    "sales_manager": ("Sales manager", True, _modules("sales", "customers") | {"documents.view", "documents.upload"}, "Leads, quotations and customers."),
    "workforce_manager": ("Workforce manager", True, _modules("workforce") | {
        "contractors.view", "contractors.create", "contractors.edit", "tasks.view", "site.view", "documents.view", "documents.upload"},
        "Employees, attendance, assignments and contractors."),
    "safety_officer": ("Safety officer", False, _SITE_SAFETY | _modules("audits") | {
        "violations.verify", "tasks.view", "tasks.create", "site.view", "site.create", "site.edit", "documents.view", "documents.upload", "workforce.view"},
        "Cameras, violations, inspections and audits on assigned projects."),
    "site_engineer": ("Engineer", False, _SITE_SAFETY | {
        "tasks.view", "tasks.create", "tasks.edit", "tasks.own", "site.view", "site.create", "site.edit", "documents.view", "documents.upload", "audits.view",
        "audits.perform", "procurement.view", "procurement.request", "workforce.view"}, "Technical work, drawings and site observations on assigned projects."),
    "site_supervisor": ("Site supervisor", False, {
        "tasks.view", "tasks.create", "tasks.edit", "tasks.assign", "site.view", "site.create", "site.edit", "attendance.manage", "workforce.view", "documents.view",
        "documents.upload", "procurement.view", "procurement.request", "procurement.stock", "audits.view", "cameras.view", "monitoring.run", "violations.view",
        "violations.report", "violations.comment", "violations.resolve", "inspections.perform"}, "Daily work, crews and attendance on assigned sites."),
    "contractor": ("Contractor", False, {
        "tasks.own", "site.own", "finance.own", "documents.view", "documents.upload", "violations.view", "violations.report", "violations.comment", "violations.resolve"},
        "Own tasks, contracts and payments on assigned projects. No company finances."),
    "employee": ("Employee", False, {"tasks.own", "site.own", "workforce.own", "violations.report"}, "Own tasks, schedule, attendance and certificates."),
    "customer": ("Client", False, {"portal.view", "site.own"}, "Progress, shared milestones and documents, own invoices."),
    "inspector": ("Inspector", False, _READ_SITE | {
        "audits.view", "audits.create", "audits.perform", "cameras.view", "monitoring.run", "violations.report", "violations.comment", "inspections.perform",
        "reports.view", "documents.upload"}, "Inspections and audits on assigned projects."),
    "builder": ("Developer", False, _READ_SITE | {
        "audits.view", "finance.view", "cameras.view", "violations.report", "violations.comment", "reports.view", "documents.upload", "documents.commercial"},
        "Follows assigned projects, with their costs."),
    "viewer": ("Viewer", False, _READ_SITE | {"cameras.view", "reports.view"}, "Read only, without money."),
}
ADMIN_ROLES = {"owner", "admin"}


def expand(perms) -> set[str]:
    """Drops anything unknown, so a stored list can never grant something that does not exist."""
    return set(perms or ()) & ALL
