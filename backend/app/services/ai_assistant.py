import re
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.models.models import (
    Project, Task, Material, Worker, Incident, Expense, DailyReport, Vendor, Contractor, Document, Camera
)

def format_inr(amount: float) -> str:
    """Format amount in Indian Rupee format (Lakhs / Crores / Thousands)."""
    if amount is None:
        return "₹0"
    abs_amt = abs(amount)
    if abs_amt >= 10000000:
        return f"₹{amount / 10000000:.2f} Cr"
    elif abs_amt >= 100000:
        return f"₹{amount / 100000:.2f} L"
    elif abs_amt >= 1000:
        return f"₹{amount / 1000:.1f}k"
    else:
        return f"₹{amount:,.0f}"

class AIAssistantEngine:
    """
    Conversational AI Assistant strictly grounded in real-time construction database records.
    Answers builder queries with exact mathematical facts, sums, unit statuses, and safety metrics.
    """

    @classmethod
    def answer_query(cls, db: Session, query: str, project_id: Optional[int] = None) -> Dict[str, Any]:
        q = query.lower().strip()

        # 1. Project Status & Overall Timeline / Progress
        if any(w in q for w in ["status", "how is project", "progress", "completion", "overview", "timeline", "deadline", "delay"]):
            projects = db.query(Project).all() if not project_id else db.query(Project).filter(Project.id == project_id).all()
            if not projects:
                return {
                    "query": query,
                    "answer": "No projects were found in your workspace.",
                    "category": "project_status",
                    "grounded_data": {},
                    "suggested_actions": ["Create a new project", "Switch active project"]
                }

            lines = []
            for p in projects:
                gap = round(p.planned_progress - p.actual_progress, 1)
                status_note = f"⚠️ {gap}% behind schedule" if gap > 0 else "✅ On schedule"
                lines.append(
                    f"• **{p.name}** (`{p.project_code}`): **{p.actual_progress:.1f}% complete** "
                    f"(Planned: {p.planned_progress:.1f}%, Status: **{p.status.upper()}**, {status_note}). "
                    f"Budget Spent: **{format_inr(p.spent)}** of **{format_inr(p.budget)}**."
                )

            # Check for delayed tasks
            delayed_tasks = db.query(Task).filter(Task.status == "delayed").all() if not project_id else db.query(Task).filter(Task.project_id == project_id, Task.status == "delayed").all()
            task_note = ("\n\n⚠️ **Delayed Tasks (" + str(len(delayed_tasks)) + "):** " + ", ".join([t.name for t in delayed_tasks[:3]])) if delayed_tasks else ""

            answer = "Here is the real-time project progress overview:\n\n" + "\n".join(lines) + task_note
            return {
                "query": query,
                "answer": answer,
                "category": "project_status",
                "grounded_data": {"projects_count": len(projects), "delayed_tasks_count": len(delayed_tasks)},
                "suggested_actions": ["View Gantt Tasks", "Inspect Daily Site Logs", "Open Project Settings"]
            }

        # 2. Financials, Budget, Expenditure, Spending, Invoices
        elif any(w in q for w in ["spent", "spend", "cost", "budget", "finance", "expense", "money", "expenditure", "payment", "outstanding", "collection"]):
            total_budget = db.query(func.sum(Project.budget)).scalar() or 0.0
            total_spent = db.query(func.sum(Project.spent)).scalar() or 0.0
            pending_expenses = db.query(Expense).filter(Expense.payment_status.in_(["pending", "overdue"])).all()
            pending_total = sum(e.amount for e in pending_expenses)

            projects = db.query(Project).all() if not project_id else db.query(Project).filter(Project.id == project_id).all()
            breakdown = "\n".join([
                f"• **{p.name}**: Budget **{format_inr(p.budget)}** | Spent **{format_inr(p.spent)}** ({round((p.spent/p.budget*100) if p.budget else 0, 1)}%) | Surplus: **{format_inr(max(0, p.budget - p.spent))}**"
                for p in projects
            ])

            answer = (
                f"📊 **Financial & Capital Summary**:\n\n"
                f"- **Total Approved Portfolio Budget:** {format_inr(total_budget)}\n"
                f"- **Total Committed Expenditure:** {format_inr(total_spent)} ({round((total_spent/total_budget*100) if total_budget else 0, 1)}% utilization)\n"
                f"- **Remaining Capital Balance:** {format_inr(max(0, total_budget - total_spent))}\n"
                f"- **Pending / Overdue Invoices:** {len(pending_expenses)} items totaling **{format_inr(pending_total)}**\n\n"
                f"**Project Breakdown:**\n{breakdown}"
            )
            return {
                "query": query,
                "answer": answer,
                "category": "finance",
                "grounded_data": {
                    "total_budget": total_budget,
                    "total_spent": total_spent,
                    "remaining": total_budget - total_spent,
                    "pending_payments_count": len(pending_expenses)
                },
                "suggested_actions": ["Open Finance Ledger", "Approve Invoices", "Export Financial PDF"]
            }

        # 3. Materials & Inventory Stock Shortages
        elif any(w in q for w in ["material", "stock", "cement", "steel", "sand", "rebar", "shortage", "running low", "reorder", "quantity"]):
            materials = db.query(Material).all() if not project_id else db.query(Material).filter(Material.project_id == project_id).all()
            low_stock = [m for m in materials if m.current_stock <= m.min_stock_level]

            if low_stock:
                items_str = "\n".join([
                    f"• **{m.name}** ({m.category}): Current **{m.current_stock} {m.unit}** (Min Threshold: {m.min_stock_level} {m.unit}) — Storage: {m.storage_location}"
                    for m in low_stock
                ])
                answer = (
                    f"⚠️ **Attention: {len(low_stock)} raw materials are currently below their minimum safety threshold!**\n\n"
                    f"{items_str}\n\n"
                    f"💡 **Recommended Action:** Issue immediate purchase requisitions to material vendors to prevent site stoppage."
                )
            else:
                answer = f"✅ All {len(materials)} tracked materials (Cement, TMT Steel, Aggregates, Sand) are currently above minimum safety stock thresholds across sites."

            return {
                "query": query,
                "answer": answer,
                "category": "materials",
                "grounded_data": {
                    "total_materials": len(materials),
                    "low_stock_count": len(low_stock),
                    "items": [{"name": m.name, "stock": m.current_stock, "unit": m.unit} for m in low_stock]
                },
                "suggested_actions": ["Record Inward Stock", "Stock Adjustment", "Contact Material Suppliers"]
            }

        # 4. Safety Violations, Incidents & AI PPE Compliance
        elif any(w in q for w in ["safety", "violation", "incident", "ppe", "helmet", "vest", "danger", "accident", "hazard", "camera"]):
            incidents = db.query(Incident).all() if not project_id else db.query(Incident).filter(Incident.project_id == project_id).all()
            open_incidents = [i for i in incidents if i.status != "resolved"]
            critical_count = sum(1 for i in open_incidents if i.severity == "critical")
            high_count = sum(1 for i in open_incidents if i.severity == "high")

            cams = db.query(Camera).all() if not project_id else db.query(Camera).filter(Camera.project_id == project_id).all()
            online_cams = sum(1 for c in cams if c.status == "online")

            recent_list = "\n".join([
                f"• [{i.severity.upper()}] **{i.incident_code}**: {i.description} (Logged: {i.timestamp}, Status: **{i.status.upper()}**)"
                for i in open_incidents[:5]
            ])

            if open_incidents:
                answer = (
                    f"🚨 **Safety & Computer Vision Surveillance Overview**:\n\n"
                    f"- **Active Cameras:** {online_cams}/{len(cams)} online\n"
                    f"- **Open Violations:** **{len(open_incidents)}** (Critical: {critical_count}, High Priority: {high_count})\n\n"
                    f"**Latest Unresolved Incidents:**\n{recent_list}"
                )
            else:
                answer = f"🛡️ **All Clear!** Zero active safety violations or PPE breaches across {len(cams)} monitored camera feeds."

            return {
                "query": query,
                "answer": answer,
                "category": "safety",
                "grounded_data": {
                    "open_incidents": len(open_incidents),
                    "critical": critical_count,
                    "high": high_count,
                    "online_cameras": f"{online_cams}/{len(cams)}"
                },
                "suggested_actions": ["Inspect Live CCTV Monitor", "Acknowledge Safety Incidents", "Review Hazard Zones"]
            }

        # 5. Workforce & On-Site Labour Attendance
        elif any(w in q for w in ["worker", "labour", "workforce", "attendance", "on site", "mason", "carpenter", "staff"]):
            workers = db.query(Worker).all() if not project_id else db.query(Worker).filter(Worker.project_id == project_id).all()
            on_site = [w for w in workers if w.is_currently_on_site]

            roles_count: Dict[str, int] = {}
            for w in on_site:
                roles_count[w.role] = roles_count.get(w.role, 0) + 1

            role_summary = ", ".join([f"{count} {role}s" for role, count in roles_count.items()]) or "No active workforce"

            answer = (
                f"👷 **Site Workforce & Attendance Summary**:\n\n"
                f"- **Total Registered Workforce:** {len(workers)} workers\n"
                f"- **Currently Checked In On Site:** **{len(on_site)} workers**\n"
                f"- **Trade Breakdown:** {role_summary}"
            )
            return {
                "query": query,
                "answer": answer,
                "category": "workforce",
                "grounded_data": {"total_workers": len(workers), "on_site_count": len(on_site)},
                "suggested_actions": ["View Workforce Roster", "Mark Daily Attendance", "Assign Work Package"]
            }

        # 6. Contractors & Vendors
        elif any(w in q for w in ["contractor", "subcontractor", "vendor", "supplier", "trade", "contract"]):
            contractors = db.query(Contractor).all()
            vendors = db.query(Vendor).all()

            c_list = "\n".join([
                f"• **{c.company}** (Trade: {c.trade}): Contract Value **{format_inr(c.contract_value)}** — Contact: {c.name} ({c.contact_info})"
                for c in contractors[:5]
            ])

            v_list = "\n".join([
                f"• **{v.company}** ({v.category}): Contact: {v.name} ({v.phone or 'N/A'})"
                for v in vendors[:5]
            ])

            answer = (
                f"🏗️ **Stakeholders & Trade Partners**:\n\n"
                f"**Contractors ({len(contractors)}):**\n{c_list}\n\n"
                f"**Vendors & Material Suppliers ({len(vendors)}):**\n{v_list}"
            )
            return {
                "query": query,
                "answer": answer,
                "category": "stakeholders",
                "grounded_data": {"contractors_count": len(contractors), "vendors_count": len(vendors)},
                "suggested_actions": ["Manage Contractors", "Review Purchase Orders", "Add New Vendor"]
            }

        # 7. Documents, Blueprints, CAD Plans & Permits
        elif any(w in q for w in ["document", "plan", "drawing", "permit", "rera", "blueprint", "cad", "noc", "certificate"]):
            docs = db.query(Document).all() if not project_id else db.query(Document).filter(Document.project_id == project_id).all()

            docs_list = "\n".join([
                f"• **{d.title}** ({d.category.upper()} • {d.file_type.upper()} {d.file_size}) — Uploaded by {d.uploaded_by}"
                for d in docs[:6]
            ])

            answer = (
                f"📂 **Project Documents & Blueprints Archive ({len(docs)} files)**:\n\n"
                f"{docs_list if docs else 'No documents uploaded yet.'}\n\n"
                f"💡 You can open and preview all structural drawings and RERA permits directly in the Documents Hub."
            )
            return {
                "query": query,
                "answer": answer,
                "category": "documents",
                "grounded_data": {"documents_count": len(docs)},
                "suggested_actions": ["Open Documents & Plans", "Upload New Drawing", "Review RERA Approvals"]
            }

        # 8. General AI Assistant Fallback
        else:
            projects = db.query(Project).all()
            return {
                "query": query,
                "answer": (
                    f"I am your **BuildSmart Project Intelligence Assistant**. I have real-time access to your **{len(projects)} construction projects**, "
                    f"financial ledgers, flat inventory matrix, material stock levels, AI camera feeds, and worker attendance.\n\n"
                    f"**You can ask me questions like:**\n"
                    f"• *'What is our total budget and actual expenditure to date?'*\n"
                    f"• *'Which raw materials are running low on stock?'*\n"
                    f"• *'Show me active AI safety violations and camera status.'*\n"
                    f"• *'How many workers are currently on site?'*\n"
                    f"• *'List our registered trade contractors and contract values.'*\n"
                    f"• *'What drawings and RERA permits are uploaded for this site?'*"
                ),
                "category": "general",
                "grounded_data": {"projects_count": len(projects)},
                "suggested_actions": [
                    "What is our total budget and expenditure?",
                    "Which materials are running low?",
                    "Show active safety violations",
                    "How many workers are on site?"
                ]
            }
