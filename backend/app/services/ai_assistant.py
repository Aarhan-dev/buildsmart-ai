import re
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.models.models import (
    Project, Task, Material, Worker, Incident, Expense, DailyReport, Vendor, Contractor
)

class AIAssistantEngine:
    """
    Conversational AI Assistant strictly grounded in real-time construction database records.
    Answers builder queries with exact mathematical facts, sums, and status indicators.
    """
    
    @staticmethod
    def answer_query(db: Session, query: str, project_id: int = None) -> Dict[str, Any]:
        q = query.lower().strip()
        
        # 1. Project Status & Overall Progress
        if any(w in q for w in ["status", "how is project", "progress", "completion", "overview"]):
            projects = db.query(Project).all() if not project_id else db.query(Project).filter(Project.id == project_id).all()
            if not projects:
                return {
                    "query": query,
                    "answer": "No matching projects were found in the database.",
                    "category": "project_status",
                    "grounded_data": {},
                    "suggested_actions": ["Create a new project", "Switch project filter"]
                }
            
            lines = []
            for p in projects:
                gap = round(p.planned_progress - p.actual_progress, 1)
                status_note = f"{gap}% behind schedule" if gap > 0 else "on schedule"
                lines.append(f"• **{p.name}** ({p.project_code}): **{p.actual_progress}% complete** (Planned: {p.planned_progress}%, Status: {p.status.upper()}, {status_note}). Budget spent: ${p.spent:,.0f} of ${p.budget:,.0f}.")
            
            answer = "Here is the current project progress overview:\n\n" + "\n".join(lines)
            return {
                "query": query,
                "answer": answer,
                "category": "project_status",
                "grounded_data": {"projects_count": len(projects)},
                "suggested_actions": ["View Project Gantt chart", "Inspect Daily Site Reports", "Review Milestones"]
            }

        # 2. Financials, Budget, Expenditure, Spending
        elif any(w in q for w in ["spent", "spend", "cost", "budget", "finance", "expense", "money", "expenditure", "payment"]):
            total_budget = db.query(func.sum(Project.budget)).scalar() or 0.0
            total_spent = db.query(func.sum(Project.spent)).scalar() or 0.0
            pending_expenses = db.query(Expense).filter(Expense.payment_status.in_(["pending", "overdue"])).all()
            pending_total = sum(e.amount for e in pending_expenses)
            
            projects = db.query(Project).all()
            breakdown = "\n".join([
                f"• **{p.name}**: Budget ${p.budget:,.0f} | Spent ${p.spent:,.0f} ({round((p.spent/p.budget*100) if p.budget else 0, 1)}%) | Remaining: ${(p.budget - p.spent):,.0f}"
                for p in projects
            ])
            
            answer = (
                f"**Financial Summary**:\n\n"
                f"- **Total Portfolio Budget:** ${total_budget:,.2f}\n"
                f"- **Total Spent to Date:** ${total_spent:,.2f} ({round((total_spent/total_budget*100) if total_budget else 0, 1)}% utilization)\n"
                f"- **Remaining Portfolio Balance:** ${(total_budget - total_spent):,.2f}\n"
                f"- **Pending / Overdue Invoices:** {len(pending_expenses)} items totaling **${pending_total:,.2f}**\n\n"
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
                "suggested_actions": ["Open Finance Ledger", "Approve Pending Invoices", "Export Financial PDF"]
            }

        # 3. Materials & Inventory Shortages
        elif any(w in q for w in ["material", "inventory", "stock", "cement", "steel", "shortage", "running low", "reorder"]):
            materials = db.query(Material).all() if not project_id else db.query(Material).filter(Material.project_id == project_id).all()
            low_stock = [m for m in materials if m.current_stock <= m.min_stock_level]
            
            if low_stock:
                items_str = "\n".join([
                    f"• **{m.name}** ({m.category}): Current **{m.current_stock} {m.unit}** (Min Threshold: {m.min_stock_level} {m.unit}) - Location: {m.storage_location}"
                    for m in low_stock
                ])
                answer = (
                    f"⚠️ **Attention: {len(low_stock)} materials are currently below their minimum threshold!**\n\n"
                    f"{items_str}\n\n"
                    f"Recommended Action: Issue purchase requisitions to avoid construction stoppage."
                )
            else:
                answer = f"✅ All {len(materials)} tracked materials are currently above minimum safety stock thresholds across sites."
                
            return {
                "query": query,
                "answer": answer,
                "category": "inventory",
                "grounded_data": {
                    "total_materials": len(materials),
                    "low_stock_count": len(low_stock),
                    "items": [{"name": m.name, "stock": m.current_stock, "unit": m.unit} for m in low_stock]
                },
                "suggested_actions": ["Record Purchase Order", "Stock Adjustment", "View Supplier Contacts"]
            }

        # 4. Safety Violations & Incidents & PPE
        elif any(w in q for w in ["safety", "violation", "incident", "ppe", "helmet", "vest", "danger", "accident", "hazard"]):
            incidents = db.query(Incident).all() if not project_id else db.query(Incident).filter(Incident.project_id == project_id).all()
            open_incidents = [i for i in incidents if i.status != "resolved"]
            critical_count = sum(1 for i in open_incidents if i.severity == "critical")
            high_count = sum(1 for i in open_incidents if i.severity == "high")
            
            recent_list = "\n".join([
                f"• [{i.severity.upper()}] **{i.incident_code}** - {i.description} ({i.timestamp}, Status: {i.status.upper()})"
                for i in open_incidents[:5]
            ])
            
            score = max(50, 100 - (len(open_incidents) * 5) - (critical_count * 10))
            
            answer = (
                f"🛡️ **Site Safety Report**:\n\n"
                f"- **Current Safety Score:** **{score} / 100**\n"
                f"- **Active Safety Incidents:** **{len(open_incidents)}** ({critical_count} critical, {high_count} high priority)\n"
                f"- **Total Lifetime Incidents Recorded:** {len(incidents)}\n\n"
                f"**Active Violations:**\n"
                f"{recent_list if recent_list else 'No active violations logged.'}"
            )
            return {
                "query": query,
                "answer": answer,
                "category": "safety",
                "grounded_data": {
                    "safety_score": score,
                    "open_incidents": len(open_incidents),
                    "critical_count": critical_count
                },
                "suggested_actions": ["View Live Camera Feeds", "Acknowledge Incidents", "Review Safety Heatmap"]
            }

        # 5. Workers, Labour, Attendance & Subcontractors
        elif any(w in q for w in ["worker", "labour", "labor", "workforce", "attendance", "on site", "contractor", "mason", "electrician"]):
            workers = db.query(Worker).all() if not project_id else db.query(Worker).filter(Worker.project_id == project_id).all()
            on_site = [w for w in workers if w.is_currently_on_site]
            contractors = db.query(Contractor).all()
            
            roles_count = {}
            for w in on_site:
                roles_count[w.role] = roles_count.get(w.role, 0) + 1
            
            roles_breakdown = ", ".join([f"{count} {role}s" for role, count in roles_count.items()])
            
            answer = (
                f"👷 **Workforce & Site Presence**:\n\n"
                f"- **Total Registered Workers:** {len(workers)}\n"
                f"- **Workers Currently on Site:** **{len(on_site)} active personnel**\n"
                f"- **Active Trade Breakdown:** {roles_breakdown if roles_breakdown else 'None checked in'}\n"
                f"- **Active Subcontractor Teams:** {len(contractors)} partners engaged."
            )
            return {
                "query": query,
                "answer": answer,
                "category": "workforce",
                "grounded_data": {
                    "total_workers": len(workers),
                    "active_on_site": len(on_site),
                    "contractors_count": len(contractors)
                },
                "suggested_actions": ["Check Attendance Roster", "Allocate Workers to Tasks", "Contractor Performance"]
            }

        # 6. Delayed Tasks & Overdue Deadlines
        elif any(w in q for w in ["task", "delayed", "overdue", "deadline", "milestone", "schedule"]):
            tasks = db.query(Task).all() if not project_id else db.query(Task).filter(Task.project_id == project_id).all()
            delayed_tasks = [t for t in tasks if t.status == "delayed" or (t.status != "completed" and t.priority == "urgent")]
            in_prog = [t for t in tasks if t.status == "in_progress"]
            
            delayed_str = "\n".join([
                f"• **{t.name}** (Priority: {t.priority.upper()}, Progress: {t.completion_percentage}%, Deadline: {t.deadline})"
                for t in delayed_tasks
            ])
            
            answer = (
                f"📋 **Task & Milestone Status**:\n\n"
                f"- **Total Tasks:** {len(tasks)}\n"
                f"- **In Progress:** {len(in_prog)}\n"
                f"- **Delayed / Critical Attention Required:** **{len(delayed_tasks)} tasks**\n\n"
                f"{delayed_str if delayed_str else 'No delayed tasks recorded.'}"
            )
            return {
                "query": query,
                "answer": answer,
                "category": "tasks",
                "grounded_data": {
                    "total_tasks": len(tasks),
                    "delayed_count": len(delayed_tasks)
                },
                "suggested_actions": ["Open Kanban Board", "Reassign Task Contractor", "Update Completion %"]
            }

        # Default fallback with grounded stats
        projects_count = db.query(Project).count()
        workers_count = db.query(Worker).count()
        total_budget = db.query(func.sum(Project.budget)).scalar() or 0.0
        
        answer = (
            f"I have direct access to your BuildSmart AI database tracking **{projects_count} active projects**, "
            f"**{workers_count} workers**, and **${total_budget:,.0f} in capital projects**.\n\n"
            f"You can ask me questions such as:\n"
            f"- *'What is the progress and status of Skyline Towers?'*\n"
            f"- *'How much budget have we spent across all sites?'*\n"
            f"- *'Which materials are running low on stock?'*\n"
            f"- *'Show me active safety violations and PPE compliance.'*\n"
            f"- *'How many workers are currently on site?'*"
        )
        return {
            "query": query,
            "answer": answer,
            "category": "general",
            "grounded_data": {"projects_count": projects_count, "workers_count": workers_count},
            "suggested_actions": ["Check Budget vs Actual", "Inspect Low Stock Items", "View Safety Incidents"]
        }
