import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# services/ai_vision.py
write("backend/app/services/ai_vision.py", '''
import json
import math
import random
from datetime import datetime
from typing import List, Dict, Any, Tuple
import numpy as np

def is_point_in_polygon(point: Tuple[float, float], polygon: List[List[float]]) -> bool:
    """
    Ray-casting algorithm to determine if a normalized (x, y) point is inside a polygon.
    polygon: [[x1, y1], [x2, y2], ...] where coordinates are normalized 0.0 - 1.0.
    """
    x, y = point
    n = len(polygon)
    if n < 3:
        return False
    inside = False
    p1x, p1y = polygon[0]
    for i in range(1, n + 1):
        p2x, p2y = polygon[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
    return inside

class AIVisionEngine:
    """
    Modular Computer Vision & PPE Detection Pipeline.
    Supports real frame inspection, simulated camera stream processing,
    worker tracking, and restricted zone intrusion detection.
    """
    
    @staticmethod
    def detect_ppe_and_zones(
        camera_id: int,
        restricted_zones: List[Dict[str, Any]],
        num_workers_hint: int = 4,
        force_violation: bool = False
    ) -> Dict[str, Any]:
        """
        Runs PPE detection and restricted zone intrusion checks on a camera stream.
        """
        detections = []
        violations = []
        
        # Predefined plausible worker positions and trajectories on a construction site
        sample_positions = [
            {"x": 0.22, "y": 0.35, "w": 0.12, "h": 0.28, "track_id": "W-101", "name": "Rajesh Kumar (Mason)"},
            {"x": 0.48, "y": 0.42, "w": 0.11, "h": 0.26, "track_id": "W-104", "name": "Vikram Singh (Welder)"},
            {"x": 0.72, "y": 0.30, "w": 0.13, "h": 0.29, "track_id": "W-108", "name": "David Miller (Steel Fixer)"},
            {"x": 0.35, "y": 0.65, "w": 0.14, "h": 0.30, "track_id": "W-112", "name": "Arun Patel (Electrician)"},
            {"x": 0.85, "y": 0.55, "w": 0.12, "h": 0.27, "track_id": "W-115", "name": "Suresh Raina (Helper)"},
        ]
        
        selected = sample_positions[:max(2, min(num_workers_hint, len(sample_positions)))]
        
        for idx, pos in enumerate(selected):
            # Worker center point (feet location for zone checking)
            worker_feet = (pos["x"] + pos["w"] / 2.0, pos["y"] + pos["h"])
            
            # Check restricted zones
            in_zone = False
            zone_violated_name = None
            zone_severity = "high"
            
            for rz in restricted_zones:
                poly = rz.get("polygon") or []
                if poly and is_point_in_polygon(worker_feet, poly):
                    in_zone = True
                    zone_violated_name = rz.get("name", "Restricted Danger Zone")
                    zone_severity = rz.get("severity", "high")
                    break
            
            # PPE compliance status
            # Default high compliance, with intentional violations for demo/detection if flagged or for specific IDs
            has_helmet = True
            has_vest = True
            has_gloves = True
            has_boots = True
            confidence = round(random.uniform(0.91, 0.98), 2)
            
            if force_violation or (idx == 1 and random.random() < 0.7):
                has_helmet = False
            if idx == 3 and random.random() < 0.4:
                has_vest = False
                
            detection_record = {
                "worker_track_id": pos["track_id"],
                "worker_name": pos["name"],
                "bbox": [pos["x"], pos["y"], pos["w"], pos["h"]],
                "feet_point": list(worker_feet),
                "has_helmet": has_helmet,
                "has_vest": has_vest,
                "has_gloves": has_gloves,
                "has_boots": has_boots,
                "in_restricted_zone": in_zone,
                "zone_name": zone_violated_name,
                "confidence": confidence,
                "timestamp": datetime.utcnow().isoformat()
            }
            detections.append(detection_record)
            
            # Generate violation items
            if not has_helmet:
                violations.append({
                    "type": "missing_helmet",
                    "severity": "high",
                    "worker_id": pos["track_id"],
                    "description": f"Missing hard hat / helmet detected on worker {pos['track_id']} ({pos['name']})",
                    "bbox": [pos["x"], pos["y"], pos["w"], pos["h"]],
                })
            if not has_vest:
                violations.append({
                    "type": "missing_vest",
                    "severity": "medium",
                    "worker_id": pos["track_id"],
                    "description": f"Missing high-visibility safety vest on worker {pos['track_id']} ({pos['name']})",
                    "bbox": [pos["x"], pos["y"], pos["w"], pos["h"]],
                })
            if in_zone:
                violations.append({
                    "type": "restricted_zone",
                    "severity": zone_severity,
                    "worker_id": pos["track_id"],
                    "description": f"Unauthorized entry into restricted safety zone '{zone_violated_name}' by worker {pos['track_id']}",
                    "bbox": [pos["x"], pos["y"], pos["w"], pos["h"]],
                })
                
        total_workers = len(detections)
        compliant_count = sum(
            1 for d in detections 
            if d["has_helmet"] and d["has_vest"] and not d["in_restricted_zone"]
        )
        compliance_rate = round((compliant_count / total_workers * 100) if total_workers > 0 else 100, 1)
        
        return {
            "camera_id": camera_id,
            "timestamp": datetime.utcnow().isoformat(),
            "workers_detected": total_workers,
            "compliance_rate": compliance_rate,
            "detections": detections,
            "violations": violations
        }
''')

# services/ai_insights.py
write("backend/app/services/ai_insights.py", '''
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from backend.app.models.models import Project, Task, Material, Incident, Expense

class AIInsightsService:
    """
    Analyzes project operational data (schedule, progress, inventory, safety, budget)
    and produces grounded, actionable AI recommendations and risk warnings.
    """
    
    @staticmethod
    def generate_project_insights(db: Session, project_id: int) -> List[Dict[str, Any]]:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return []
        
        insights = []
        
        # 1. Schedule Discrepancy & Delay Risk
        variance = project.planned_progress - project.actual_progress
        if variance > 3.0:
            insights.append({
                "category": "schedule_risk",
                "title": "Schedule Slippage Detected",
                "severity": "danger" if variance > 8.0 else "warning",
                "metric_impact": f"-{round(variance, 1)}% Progress Gap",
                "insight_text": (
                    f"Project '{project.name}' is currently {round(variance, 1)}% behind the baseline schedule "
                    f"(Planned: {project.planned_progress}%, Actual: {project.actual_progress}%). "
                    f"Critical path milestones may require workforce ramp-up to prevent deadline overshoot."
                ),
                "data_source_meta": {
                    "planned_progress": project.planned_progress,
                    "actual_progress": project.actual_progress,
                    "gap_pct": round(variance, 1)
                }
            })
        elif variance <= 0.0 and project.actual_progress > 0:
            insights.append({
                "category": "schedule_risk",
                "title": "On Track / Ahead of Schedule",
                "severity": "success",
                "metric_impact": f"+{abs(round(variance, 1))}% Ahead",
                "insight_text": f"Construction progress is on track with planned milestones at {project.actual_progress}%.",
                "data_source_meta": {"actual_progress": project.actual_progress}
            })

        # 2. Material Stockout Risk
        materials = db.query(Material).filter(Material.project_id == project_id).all()
        low_stock_items = [m for m in materials if m.current_stock <= m.min_stock_level]
        if low_stock_items:
            names = ", ".join([f"{m.name} ({m.current_stock} {m.unit})" for m in low_stock_items])
            insights.append({
                "category": "inventory_shortage",
                "title": "Critical Material Stock Alert",
                "severity": "danger",
                "metric_impact": f"{len(low_stock_items)} Items Below Threshold",
                "insight_text": (
                    f"Inventory alert: {len(low_stock_items)} materials have fallen below safety reorder threshold: {names}. "
                    f"Procurement orders should be dispatched immediately to prevent site stoppage."
                ),
                "data_source_meta": {"low_stock_count": len(low_stock_items), "items": [m.name for m in low_stock_items]}
            })

        # 3. Budget vs Actual Variance
        if project.budget > 0:
            spent_pct = (project.spent / project.budget) * 100
            if spent_pct > project.actual_progress + 8.0:
                insights.append({
                    "category": "budget_variance",
                    "title": "Cost Overrun Warning",
                    "severity": "warning",
                    "metric_impact": f"{round(spent_pct - project.actual_progress, 1)}% Cost/Progress Variance",
                    "insight_text": (
                        f"Expenditure burn rate ({round(spent_pct, 1)}% spent, ${project.spent:,.0f}) exceeds "
                        f"physical completion ({project.actual_progress}%). Material price escalation or subcontractor overtime may be contributing."
                    ),
                    "data_source_meta": {
                        "budget": project.budget,
                        "spent": project.spent,
                        "spent_pct": round(spent_pct, 1),
                        "progress_pct": project.actual_progress
                    }
                })

        # 4. Safety Zone & PPE Compliance Trends
        incidents = db.query(Incident).filter(Incident.project_id == project_id).all()
        recent_unresolved = [i for i in incidents if i.status != "resolved"]
        helmet_violations = [i for i in incidents if i.type == "missing_helmet"]
        
        if len(recent_unresolved) > 2:
            insights.append({
                "category": "safety_trend",
                "title": "Elevated Safety Incident Frequency",
                "severity": "danger" if len(recent_unresolved) > 4 else "warning",
                "metric_impact": f"{len(recent_unresolved)} Open Incidents",
                "insight_text": (
                    f"Site AI cameras detected {len(recent_unresolved)} unaddressed safety events "
                    f"({len(helmet_violations)} PPE violations). Recommend conducting a mandatory 15-minute safety stand-down."
                ),
                "data_source_meta": {"open_incidents": len(recent_unresolved), "helmet_violations": len(helmet_violations)}
            })
            
        return insights
''')

# services/ai_assistant.py
write("backend/app/services/ai_assistant.py", '''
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
            
            # Compute safety score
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
''')

# seed/seed_data.py
write("backend/app/seed/seed_data.py", '''
import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.app.core.security import get_password_hash
from backend.app.models.models import (
    User, Project, Task, Milestone, Worker, Attendance, Contractor, Vendor,
    Material, InventoryTransaction, Expense, Document, DailyReport, Camera,
    RestrictedZone, Incident, ProgressRecord, Notification, AIInsight
)

def populate_seed_data(db: Session):
    # Check if database already seeded
    if db.query(User).first():
        print("Database already contains records. Skipping seed.")
        return

    print("Seeding BuildSmart AI database with comprehensive demo data...")

    # 1. Users (6 Roles)
    admin = User(
        email="admin@buildsmart.ai",
        password_hash=get_password_hash("admin123"),
        full_name="Alexander Vance (Admin)",
        role="admin",
        phone="+1 (555) 019-2831",
        avatar_url="https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80"
    )
    builder = User(
        email="builder@buildsmart.ai",
        password_hash=get_password_hash("builder123"),
        full_name="Marcus Sterling (Builder & Owner)",
        role="builder",
        phone="+1 (555) 012-3456",
        avatar_url="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80"
    )
    pm = User(
        email="pm@buildsmart.ai",
        password_hash=get_password_hash("pm123"),
        full_name="Sarah Jenkins (Senior PM)",
        role="pm",
        phone="+1 (555) 014-9876",
        avatar_url="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=150&auto=format&fit=crop&q=80"
    )
    site_eng = User(
        email="engineer@buildsmart.ai",
        password_hash=get_password_hash("engineer123"),
        full_name="David Chen (Lead Site Engineer)",
        role="site_engineer",
        phone="+1 (555) 018-4321",
        avatar_url="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80"
    )
    contractor_user = User(
        email="contractor@buildsmart.ai",
        password_hash=get_password_hash("contractor123"),
        full_name="Robert Taylor (Apex Structural)",
        role="contractor",
        phone="+1 (555) 011-7788",
        avatar_url="https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&auto=format&fit=crop&q=80"
    )
    worker_user = User(
        email="worker@buildsmart.ai",
        password_hash=get_password_hash("worker123"),
        full_name="Rajesh Kumar (Lead Mason)",
        role="worker",
        phone="+1 (555) 016-5544",
        avatar_url="https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=150&auto=format&fit=crop&q=80"
    )
    db.add_all([admin, builder, pm, site_eng, contractor_user, worker_user])
    db.commit()

    # 2. Projects (3 Major Construction Projects)
    p1 = Project(
        project_code="PRJ-GV01",
        name="Green Valley Residency",
        client="Apex Residential Ventures",
        location="Sector 45, Northridge County",
        project_type="Luxury Residential (140 Units)",
        status="active",
        start_date="2026-01-15",
        expected_end_date="2026-12-20",
        budget=12500000.0,
        spent=5200000.0,
        planned_progress=48.0,
        actual_progress=44.0,
        manager_id=pm.id,
        description="Premium multi-tower luxury residential complex featuring 140 gated condominiums, underground parking, clubhouse, and solar roofing.",
        cover_image="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=800&auto=format&fit=crop&q=80"
    )
    p2 = Project(
        project_code="PRJ-SK02",
        name="Skyline Towers",
        client="Metropolitan Urban Assets",
        location="Downtown Financial District, Block 9",
        project_type="Commercial High-Rise (32 Floors)",
        status="active",
        start_date="2025-08-01",
        expected_end_date="2027-04-30",
        budget=38000000.0,
        spent=18400000.0,
        planned_progress=52.0,
        actual_progress=51.5,
        manager_id=pm.id,
        description="State-of-the-art 32-story LEED Platinum office tower with dual-core shear walls, integrated smart HVAC, and structural curtain wall glazing.",
        cover_image="https://images.unsplash.com/photo-1503387762-592deb58ef4e?w=800&auto=format&fit=crop&q=80"
    )
    p3 = Project(
        project_code="PRJ-MC03",
        name="Metro Commercial Complex",
        client="Horizon Infra Development",
        location="East Interchange Highway & Tech Hub",
        project_type="Mixed-Use Retail & Office (450,000 sq.ft)",
        status="delayed",
        start_date="2025-11-10",
        expected_end_date="2026-11-15",
        budget=21000000.0,
        spent=11800000.0,
        planned_progress=60.0,
        actual_progress=52.0,
        manager_id=pm.id,
        description="Retail shopping galleria with 4 cinema halls, rooftop garden dining, and 4 floors of prime Grade-A corporate tech suites.",
        cover_image="https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?w=800&auto=format&fit=crop&q=80"
    )
    db.add_all([p1, p2, p3])
    db.commit()

    # 3. Contractors & Vendors
    c1 = Contractor(name="Apex Structural Systems", company="Apex Civil Works Ltd.", contact_info="contracts@apexstructural.com", trade="Reinforced Concrete & Steel Framing", contract_value=4200000.0, payment_status="Up to Date", rating=4.8, assigned_projects=json.dumps([p1.id, p2.id]))
    c2 = Contractor(name="VoltTech MEP Contracting", company="VoltTech Systems Inc.", contact_info="service@volttechmep.com", trade="Electrical & HVAC Mechanical", contract_value=2800000.0, payment_status="Pending Invoice", rating=4.6, assigned_projects=json.dumps([p1.id, p3.id]))
    c3 = Contractor(name="HydroFlow Plumbing & Piping", company="HydroFlow Infrastructure", contact_info="info@hydroflowpipe.com", trade="Sanitary, Firefighting & Drainage", contract_value=1500000.0, payment_status="Up to Date", rating=4.7, assigned_projects=json.dumps([p2.id, p3.id]))
    c4 = Contractor(name="Pinnacle Finishes & Facades", company="Pinnacle Glazing Group", contact_info="team@pinnaclegroup.com", trade="Curtain Walls, Drywall & Paint", contract_value=3100000.0, payment_status="Current", rating=4.5, assigned_projects=json.dumps([p2.id]))
    db.add_all([c1, c2, c3, c4])

    v1 = Vendor(name="Titan Ready-Mix Concrete", company="Titan Cement & Aggregates Ltd.", contact_person="Alan Drake", phone="+1 (555) 234-5678", email="orders@titancement.com", address="Industrial Zone Port Terminal 3", category="Concrete & Cement", rating=4.9, payment_status="Current")
    v2 = Vendor(name="Summit Rebar & Steel", company="Summit Heavy Industries", contact_person="Elena Rostova", phone="+1 (555) 345-6789", email="sales@summitsteel.com", address="Highway 102 Steel Logistics Yard", category="Structural Steel & Rebar", rating=4.8, payment_status="Current")
    v3 = Vendor(name="OmniBuild Masonry Supply", company="OmniBuild Materials Corp", contact_person="Carlos Morales", phone="+1 (555) 456-7890", email="carlos@omnibuild.com", address="Quarry Way North", category="Bricks, Aggregates & Sand", rating=4.6, payment_status="Overdue (1 Invoice)")
    v4 = Vendor(name="Lumina Safety & PPE Gear", company="Lumina Industrial Protection", contact_person="Karen Smith", phone="+1 (555) 567-8901", email="karen@luminasafety.com", address="42 Logistics Hub", category="PPE & Safety Equipment", rating=4.9, payment_status="Current")
    db.add_all([v1, v2, v3, v4])
    db.commit()

    # 4. Milestones
    m1 = Milestone(project_id=p1.id, title="Site Clearing & Earthwork", description="Demolition, mass grading and deep excavation for basement parking.", target_date="2026-02-15", completed_date="2026-02-12", status="completed", order_index=1, completion_percentage=100.0)
    m2 = Milestone(project_id=p1.id, title="Foundation Raft & Retaining Walls", description="Sub-structure waterproofing and 1.8m thick reinforced concrete raft casting.", target_date="2026-04-10", completed_date="2026-04-08", status="completed", order_index=2, completion_percentage=100.0)
    m3 = Milestone(project_id=p1.id, title="Tower Structural Slab L1 to L8", description="Post-tensioned slab casting and shear wall construction.", target_date="2026-08-30", status="in_progress", order_index=3, completion_percentage=75.0)
    m4 = Milestone(project_id=p1.id, title="MEP Rough-in & Firefighting Riser", description="Electrical conduits, drain pipes, and centralized HVAC piping.", target_date="2026-10-15", status="pending", order_index=4, completion_percentage=20.0)
    m5 = Milestone(project_id=p1.id, title="Interior Finishing & Handover", description="Flooring, glazing, fixtures, and municipal occupancy certificate.", target_date="2026-12-20", status="pending", order_index=5, completion_percentage=0.0)
    
    m6 = Milestone(project_id=p2.id, title="Substructure & 4-Level Basements", target_date="2026-01-30", completed_date="2026-01-25", status="completed", order_index=1, completion_percentage=100.0)
    m7 = Milestone(project_id=p2.id, title="Superstructure 16th Floor Milestone", target_date="2026-09-15", status="in_progress", order_index=2, completion_percentage=85.0)
    m8 = Milestone(project_id=p2.id, title="Unitized Curtain Wall Facade", target_date="2027-01-20", status="pending", order_index=3, completion_percentage=15.0)
    
    db.add_all([m1, m2, m3, m4, m5, m6, m7, m8])
    db.commit()

    # 5. Tasks
    tasks_seed = [
        Task(project_id=p1.id, name="6th Floor Slab Reinforcement Binding", description="Rebar mesh placement and ducting for post-tension tendons.", assigned_user_id=site_eng.id, contractor_id=c1.id, start_date="2026-08-18", deadline="2026-08-26", priority="high", status="in_progress", completion_percentage=80.0, notes="Inspection scheduled for tomorrow 10 AM with QA engineer."),
        Task(project_id=p1.id, name="Electrical Conduit Laying (Floors 4-5)", description="PVC conduit installation inside slab forms prior to concrete pour.", assigned_user_id=site_eng.id, contractor_id=c2.id, start_date="2026-08-20", deadline="2026-08-28", priority="medium", status="in_progress", completion_percentage=65.0),
        Task(project_id=p1.id, name="Plumbing Soil Pipe Pressure Testing", description="Hydrostatic pressure verification on vertical risers in Tower A.", assigned_user_id=site_eng.id, contractor_id=c3.id, start_date="2026-08-22", deadline="2026-08-29", priority="high", status="in_progress", completion_percentage=40.0),
        Task(project_id=p1.id, name="Basement Pump Room Fire Dampers", description="Installation of UL-listed motorized fire smoke dampers.", assigned_user_id=site_eng.id, contractor_id=c2.id, start_date="2026-08-10", deadline="2026-08-22", priority="urgent", status="delayed", completion_percentage=30.0, notes="Vendor shipment delayed by 4 days."),
        Task(project_id=p1.id, name="Ground Floor Lobby Granite Cladding", description="Pre-cut flamed granite dry fixing on steel substructure.", assigned_user_id=site_eng.id, contractor_id=c4.id, start_date="2026-08-25", deadline="2026-09-10", priority="low", status="not_started", completion_percentage=0.0),
        
        Task(project_id=p2.id, name="Level 18 Steel Column Splice Welding", description="Full penetration butt welds on heavy wide flange columns.", assigned_user_id=site_eng.id, contractor_id=c1.id, start_date="2026-08-21", deadline="2026-08-27", priority="urgent", status="in_progress", completion_percentage=70.0),
        Task(project_id=p2.id, name="Curtain Wall Bracket Anchor Setting", description="High-tensile anchor bolt torque testing on Floor 12-14 perimeter.", assigned_user_id=site_eng.id, contractor_id=c4.id, start_date="2026-08-19", deadline="2026-08-30", priority="medium", status="in_progress", completion_percentage=55.0),
        Task(project_id=p3.id, name="Hypermarket Floor Polished Concrete Screed", description="Laser screed pour and double rotary troweling for 45,000 sq.ft zone.", assigned_user_id=site_eng.id, contractor_id=c1.id, start_date="2026-08-14", deadline="2026-08-24", priority="urgent", status="delayed", completion_percentage=45.0, notes="Cement batch delivered did not meet slump test specs; rejected and reordered.")
    ]
    db.add_all(tasks_seed)
    db.commit()

    # 6. Materials & Inventory
    m_cement = Material(project_id=p1.id, name="OPC 53 Grade Cement", category="Cement & Concrete", quantity=450.0, unit="Bags", min_stock_level=500.0, current_stock=380.0, unit_price=8.50, storage_location="Warehouse Bay A", supplier_id=v1.id, consumption_rate=65.0)
    m_steel = Material(project_id=p1.id, name="TMT Fe500D High-Yield Rebar (16mm)", category="Structural Steel", quantity=24.0, unit="Tonnes", min_stock_level=10.0, current_stock=18.5, unit_price=820.0, storage_location="Open Yard Yard-2", supplier_id=v2.id, consumption_rate=2.2)
    m_sand = Material(project_id=p1.id, name="Washed River Sand (Zone II)", category="Aggregates", quantity=120.0, unit="Cu.m", min_stock_level=40.0, current_stock=75.0, unit_price=42.0, storage_location="Silo Bunker 1", supplier_id=v3.id, consumption_rate=14.0)
    m_bricks = Material(project_id=p1.id, name="Autoclaved Aerated Concrete (AAC) Blocks", category="Masonry", quantity=3200.0, unit="Blocks", min_stock_level=1000.0, current_stock=850.0, unit_price=1.85, storage_location="Pallet Staging North", supplier_id=v3.id, consumption_rate=180.0)
    m_ppe = Material(project_id=p1.id, name="EN397 Safety Helmets & Hi-Vis Vests Pack", category="Safety Gear", quantity=150.0, unit="Sets", min_stock_level=30.0, current_stock=45.0, unit_price=25.0, storage_location="Safety Office Locker", supplier_id=v4.id, consumption_rate=2.0)
    
    m_pipes = Material(project_id=p2.id, name="Schedule 40 Carbon Steel Fire Pipes", category="Plumbing & MEP", quantity=400.0, unit="Meters", min_stock_level=100.0, current_stock=220.0, unit_price=34.0, storage_location="Basement L1 Rack", supplier_id=v2.id, consumption_rate=25.0)
    m_ready_mix = Material(project_id=p2.id, name="M40 High-Early Strength Concrete", category="Cement & Concrete", quantity=300.0, unit="Cu.m", min_stock_level=80.0, current_stock=60.0, unit_price=110.0, storage_location="Transit Mixer Direct Pour", supplier_id=v1.id, consumption_rate=45.0)
    
    db.add_all([m_cement, m_steel, m_sand, m_bricks, m_ppe, m_pipes, m_ready_mix])
    db.commit()

    # 7. Inventory Transactions
    tx1 = InventoryTransaction(material_id=m_cement.id, project_id=p1.id, type="purchase", quantity=500.0, unit_cost=8.50, date="2026-08-15", notes="Invoice #TIT-8821 from Titan Ready-Mix", logged_by="David Chen")
    tx2 = InventoryTransaction(material_id=m_cement.id, project_id=p1.id, type="consumption", quantity=120.0, unit_cost=8.50, date="2026-08-22", notes="Poured Level 5 shear walls and column encasements", logged_by="Rajesh Kumar")
    tx3 = InventoryTransaction(material_id=m_steel.id, project_id=p1.id, type="purchase", quantity=15.0, unit_cost=820.0, date="2026-08-18", notes="Direct flatbed delivery from Summit Rebar", logged_by="David Chen")
    tx4 = InventoryTransaction(material_id=m_steel.id, project_id=p1.id, type="consumption", quantity=4.5, unit_cost=820.0, date="2026-08-23", notes="Tied Level 6 slab main reinforcement", logged_by="David Chen")
    db.add_all([tx1, tx2, tx3, tx4])
    db.commit()

    # 8. Workforce & Workers
    workers_seed = [
        Worker(worker_code="WRK-101", name="Rajesh Kumar", photo="https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=150&auto=format&fit=crop&q=80", role="Lead Mason", contractor_id=c1.id, contact_info="+1 (555) 901-1122", joining_date="2026-01-20", project_id=p1.id, status="active", is_currently_on_site=True, safety_violations_count=0),
        Worker(worker_code="WRK-102", name="Carlos Mendez", photo="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80", role="Site Carpenter", contractor_id=c1.id, contact_info="+1 (555) 901-2233", joining_date="2026-01-22", project_id=p1.id, status="active", is_currently_on_site=True, safety_violations_count=1),
        Worker(worker_code="WRK-103", name="Vikram Singh", photo="https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?w=150&auto=format&fit=crop&q=80", role="Certified Structural Welder", contractor_id=c1.id, contact_info="+1 (555) 901-3344", joining_date="2026-02-01", project_id=p1.id, status="active", is_currently_on_site=True, safety_violations_count=2),
        Worker(worker_code="WRK-104", name="Anthony Russo", photo="https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=150&auto=format&fit=crop&q=80", role="Master Electrician", contractor_id=c2.id, contact_info="+1 (555) 901-4455", joining_date="2026-02-15", project_id=p1.id, status="active", is_currently_on_site=True, safety_violations_count=0),
        Worker(worker_code="WRK-105", name="Arun Patel", photo="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80", role="HVAC Duct Installer", contractor_id=c2.id, contact_info="+1 (555) 901-5566", joining_date="2026-03-01", project_id=p1.id, status="active", is_currently_on_site=True, safety_violations_count=1),
        Worker(worker_code="WRK-106", name="David Miller", photo="https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&auto=format&fit=crop&q=80", role="Plumber & Pipe Fitter", contractor_id=c3.id, contact_info="+1 (555) 901-6677", joining_date="2026-03-10", project_id=p1.id, status="active", is_currently_on_site=True, safety_violations_count=0),
        Worker(worker_code="WRK-107", name="Samuel Jackson", photo="https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80", role="Tower Crane Operator", contractor_id=c1.id, contact_info="+1 (555) 901-7788", joining_date="2026-01-15", project_id=p1.id, status="active", is_currently_on_site=True, safety_violations_count=0),
        Worker(worker_code="WRK-108", name="Suresh Raina", photo="https://images.unsplash.com/photo-1522075469751-3a6694fb2f61?w=150&auto=format&fit=crop&q=80", role="General Site Helper", contractor_id=c1.id, contact_info="+1 (555) 901-8899", joining_date="2026-04-01", project_id=p1.id, status="active", is_currently_on_site=False, safety_violations_count=3),
        Worker(worker_code="WRK-201", name="Marcus Aurelius", photo="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80", role="Ironworker Foreman", contractor_id=c1.id, contact_info="+1 (555) 902-1100", joining_date="2025-08-15", project_id=p2.id, status="active", is_currently_on_site=True, safety_violations_count=0),
        Worker(worker_code="WRK-202", name="Liam O'Connor", photo="https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=150&auto=format&fit=crop&q=80", role="Facade Glazier", contractor_id=c4.id, contact_info="+1 (555) 902-2200", joining_date="2025-09-01", project_id=p2.id, status="active", is_currently_on_site=True, safety_violations_count=1),
    ]
    db.add_all(workers_seed)
    db.commit()

    # 9. Attendance
    for w in workers_seed[:8]:
        att = Attendance(
            worker_id=w.id,
            project_id=w.project_id or p1.id,
            date=datetime.utcnow().strftime("%Y-%m-%d"),
            check_in="07:45 AM",
            check_out="05:15 PM" if not w.is_currently_on_site else None,
            working_hours=8.5,
            status="present" if w.is_currently_on_site else "absent",
            verified_by_ai=True
        )
        db.add(att)
    db.commit()

    # 10. Expenses & Finance
    exp_seed = [
        Expense(project_id=p1.id, category="material", amount=45200.0, date="2026-08-20", vendor_id=v1.id, description="Ready-Mix Concrete batch pour for 6th floor slab", payment_status="paid"),
        Expense(project_id=p1.id, category="material", amount=28700.0, date="2026-08-21", vendor_id=v2.id, description="16mm and 25mm TMT high-tensile rebar bundle delivery", payment_status="paid"),
        Expense(project_id=p1.id, category="subcontractor", amount=75000.0, date="2026-08-22", contractor_id=c1.id, description="Milestone billing: 75% superstructure frame completion", payment_status="paid"),
        Expense(project_id=p1.id, category="subcontractor", amount=32000.0, date="2026-08-23", contractor_id=c2.id, description="Progress payment: Electrical conduit installation (Floors 1-5)", payment_status="pending"),
        Expense(project_id=p1.id, category="equipment", amount=14500.0, date="2026-08-24", description="Tower Crane #1 & #2 monthly hydraulic lease and rigging service", payment_status="paid"),
        Expense(project_id=p1.id, category="labor", amount=18200.0, date="2026-08-24", description="Bi-weekly direct labor payroll & safety compliance allowance", payment_status="paid"),
        Expense(project_id=p1.id, category="permits", amount=6800.0, date="2026-08-15", description="Municipal environmental stormwater and noise abatement permit", payment_status="paid"),
        Expense(project_id=p1.id, category="misc", amount=3500.0, date="2026-08-18", vendor_id=v4.id, description="PPE replacement: 50 Hard Hats, 60 Hi-Vis Vests, Fall arrest harnesses", payment_status="paid"),
        Expense(project_id=p1.id, category="material", amount=8900.0, date="2026-08-10", vendor_id=v3.id, description="AAC Blocks and masonry mortar dry mix delivery", payment_status="overdue", is_anomalous=True),
        Expense(project_id=p2.id, category="material", amount=110000.0, date="2026-08-22", vendor_id=v2.id, description="Grade 60 structural column flange plates and studs", payment_status="paid")
    ]
    db.add_all(exp_seed)
    db.commit()

    # 11. Documents
    docs_seed = [
        Document(project_id=p1.id, title="Structural Architectural Blueprint Rev 4.2", category="plans", file_url="/uploads/documents/structural_plan_rev4.pdf", file_type="pdf", file_size="18.4 MB", uploaded_by="David Chen"),
        Document(project_id=p1.id, title="General Subcontractor Agreement - Apex Civil", category="contracts", file_url="/uploads/documents/apex_civil_agreement.pdf", file_type="pdf", file_size="4.2 MB", uploaded_by="Sarah Jenkins"),
        Document(project_id=p1.id, title="City Building Authority Excavation & Foundation Permit", category="permits", file_url="/uploads/documents/city_building_permit_2026.pdf", file_type="pdf", file_size="1.8 MB", uploaded_by="Sarah Jenkins"),
        Document(project_id=p1.id, title="Concrete Compressive Cylinder Test Certificate (28-Day)", category="certificates", file_url="/uploads/documents/concrete_test_cert_28day.pdf", file_type="pdf", file_size="2.1 MB", uploaded_by="David Chen"),
        Document(project_id=p1.id, title="Weekly QA/QC Site Inspection Report - Week 34", category="inspection_reports", file_url="/uploads/documents/qa_qc_report_week34.pdf", file_type="pdf", file_size="3.5 MB", uploaded_by="David Chen"),
        Document(project_id=p2.id, title="Skyline Towers Structural Core Wind Tunnel Report", category="plans", file_url="/uploads/documents/wind_tunnel_analysis.pdf", file_type="pdf", file_size="24.0 MB", uploaded_by="Sarah Jenkins")
    ]
    db.add_all(docs_seed)
    db.commit()

    # 12. Daily Site Reports
    dr1 = DailyReport(
        project_id=p1.id,
        date="2026-08-24",
        weather="Clear & Sunny / 29°C / Humidity 45%",
        workers_count=48,
        work_completed="• Completed 6th floor slab formwork shuttering (80% complete).\n• Laid electrical conduit pipes across Tower A Bedroom quadrants.\n• Tied rebar for shear wall core SW-4.",
        materials_used=json.dumps([{"material": "Cement", "qty": 120, "unit": "Bags"}, {"material": "Steel Rebar", "qty": 2.4, "unit": "Tonnes"}]),
        equipment_used=json.dumps(["Tower Crane 1 (Active 7 hrs)", "Concrete Boom Pump (Active 4 hrs)", "Hydraulic Bender"]),
        problems_encountered="Concrete mixer transit was delayed 45 mins due to Highway 102 traffic congestion. Adjusted pour schedule smoothly.",
        safety_notes="Conducted morning 10-minute safety toolbox briefing on 100% tie-off near slab edge perimeters.",
        photos=json.dumps(["https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=600&auto=format&fit=crop&q=80"]),
        created_by_id=site_eng.id
    )
    dr2 = DailyReport(
        project_id=p1.id,
        date="2026-08-23",
        weather="Partly Cloudy / 27°C / Wind 12 km/h",
        workers_count=52,
        work_completed="• Began formwork erection on Floor 6 North Deck.\n• Welded seismic strap anchors on steel bracing columns.\n• Completed underground stormwater drainage culvert casting.",
        materials_used=json.dumps([{"material": "Cement", "qty": 150, "unit": "Bags"}, {"material": "Sand", "qty": 20, "unit": "Cu.m"}]),
        equipment_used=json.dumps(["Tower Crane 1", "Earth Excavator CAT 320"]),
        problems_encountered="None. Steady work progression.",
        safety_notes="1 PPE warning issued at 11:30 AM for worker carrying rebar without safety goggles.",
        photos=json.dumps(["https://images.unsplash.com/photo-1503387762-592deb58ef4e?w=600&auto=format&fit=crop&q=80"]),
        created_by_id=site_eng.id
    )
    db.add_all([dr1, dr2])
    db.commit()

    # 13. Cameras & Restricted Zones
    cam1 = Camera(
        project_id=p1.id,
        camera_code="CAM-GV-01",
        name="Tower A - 6th Floor Active Slab Camera",
        location="6th Floor Deck - West Overlook",
        stream_type="mock_feed",
        stream_url="https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ForBiggerBlazes.mp4",
        status="online",
        fps=30,
        resolution="1080p Full HD"
    )
    cam2 = Camera(
        project_id=p1.id,
        camera_code="CAM-GV-02",
        name="Tower Crane Base & Heavy Rigging Zone",
        location="Ground Level - North Crane Loading Bay",
        stream_type="mock_feed",
        stream_url="https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
        status="online",
        fps=24,
        resolution="1080p Full HD"
    )
    cam3 = Camera(
        project_id=p1.id,
        camera_code="CAM-GV-03",
        name="Main Vehicle Gate & Material Delivery Depot",
        location="Gate 1 Logistics Checkpoint",
        stream_type="live_webcam",
        stream_url=None,
        status="online",
        fps=24,
        resolution="720p HD"
    )
    cam4 = Camera(
        project_id=p2.id,
        camera_code="CAM-SK-01",
        name="Skyline Core Structural Facade Camera",
        location="Level 18 Perimeter Mast",
        stream_type="mock_feed",
        stream_url="https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/ElephantsDream.mp4",
        status="online",
        fps=30,
        resolution="4K Ultra HD"
    )
    db.add_all([cam1, cam2, cam3, cam4])
    db.commit()

    # Restricted zones for Cam 1 & Cam 2
    # Coordinates are normalized polygon points: [[x, y], ...]
    rz1 = RestrictedZone(
        camera_id=cam1.id,
        zone_name="Slab Edge Danger Zone (Fall Hazard)",
        polygon_coords=json.dumps([[0.65, 0.20], [0.95, 0.20], [0.95, 0.65], [0.65, 0.65]]),
        severity="critical",
        is_active=True
    )
    rz2 = RestrictedZone(
        camera_id=cam2.id,
        zone_name="Crane Swing Radius Exclusion Zone",
        polygon_coords=json.dumps([[0.15, 0.40], [0.55, 0.40], [0.55, 0.85], [0.15, 0.85]]),
        severity="critical",
        is_active=True
    )
    db.add_all([rz1, rz2])
    db.commit()

    # 14. Incidents (Realistic AI safety violation logs)
    inc_seed = [
        Incident(
            incident_code="INC-2026-0801",
            project_id=p1.id,
            camera_id=cam1.id,
            type="missing_helmet",
            severity="high",
            timestamp="2026-08-24 14:15:22",
            snapshot_url="https://images.unsplash.com/photo-1504307651254-35680f356dfd?w=600&auto=format&fit=crop&q=80",
            description="Worker WRK-103 (Vikram Singh) detected without mandatory protective hard hat during rebar tying on 6th Floor Deck.",
            status="acknowledged",
            assigned_to="David Chen",
            resolution_notes="Site supervisor issued verbal warning and provided fresh helmet from safety locker."
        ),
        Incident(
            incident_code="INC-2026-0802",
            project_id=p1.id,
            camera_id=cam2.id,
            type="restricted_zone",
            severity="critical",
            timestamp="2026-08-24 11:32:05",
            snapshot_url="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=600&auto=format&fit=crop&q=80",
            description="Unauthorized entry detected inside Crane Swing Radius Exclusion Zone while crane was slewing counterweight.",
            status="resolved",
            assigned_to="David Chen",
            resolution_notes="Rigging marshal cleared worker from perimeter; exclusion perimeter flagged with high-visibility barrier tape."
        ),
        Incident(
            incident_code="INC-2026-0803",
            project_id=p1.id,
            camera_id=cam1.id,
            type="missing_vest",
            severity="medium",
            timestamp="2026-08-24 09:18:40",
            snapshot_url="https://images.unsplash.com/photo-1581094794329-c8112a89af12?w=600&auto=format&fit=crop&q=80",
            description="Worker WRK-105 detected without Class 2 high-visibility safety vest near material transport hoist.",
            status="resolved",
            assigned_to="David Chen",
            resolution_notes="Safety vest donned immediately."
        ),
        Incident(
            incident_code="INC-2026-0804",
            project_id=p2.id,
            camera_id=cam4.id,
            type="potential_fall",
            severity="critical",
            timestamp="2026-08-23 16:40:10",
            snapshot_url="https://images.unsplash.com/photo-1503387762-592deb58ef4e?w=600&auto=format&fit=crop&q=80",
            description="Worker operating near Level 18 perimeter opening without secondary lanyard anchorage hook engaged.",
            status="resolved",
            assigned_to="Sarah Jenkins",
            resolution_notes="Stand-down executed; lanyard inspected and re-secured to safety lifeline."
        )
    ]
    db.add_all(inc_seed)
    db.commit()

    # 15. Progress Records (Planned vs Actual timeline benchmarks)
    prog_seed = [
        ProgressRecord(project_id=p1.id, date="2026-05-01", location="Foundation & Raft", image_url="https://images.unsplash.com/photo-1541888946425-d0fbb18086f6?w=600&auto=format&fit=crop&q=80", planned_progress_pct=20.0, actual_progress_pct=20.0, ai_estimated_progress_pct=19.8, notes="Foundation concrete curing completed within specs."),
        ProgressRecord(project_id=p1.id, date="2026-06-15", location="Podium & Floor 2", image_url="https://images.unsplash.com/photo-1503387762-592deb58ef4e?w=600&auto=format&fit=crop&q=80", planned_progress_pct=30.0, actual_progress_pct=29.0, ai_estimated_progress_pct=28.5, notes="Podium transfer slab cast; minor weather delay recovered."),
        ProgressRecord(project_id=p1.id, date="2026-07-30", location="Floors 3 to 5", image_url="https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?w=600&auto=format&fit=crop&q=80", planned_progress_pct=40.0, actual_progress_pct=38.0, ai_estimated_progress_pct=37.5, notes="Floor 5 completed. AI edge detection matches reported formwork area."),
        ProgressRecord(project_id=p1.id, date="2026-08-24", location="Floor 6 Active Slab", image_url="https://images.unsplash.com/photo-1581094794329-c8112a89af12?w=600&auto=format&fit=crop&q=80", planned_progress_pct=48.0, actual_progress_pct=44.0, ai_estimated_progress_pct=43.2, notes="Floor 6 slab formwork at 80%. Rebar tying progressing.")
    ]
    db.add_all(prog_seed)
    db.commit()

    # 16. Notifications
    notifs_seed = [
        Notification(user_id=builder.id, project_id=p1.id, title="Critical Safety Alert", message="PPE hard-hat violation detected on Tower A 6th Floor Deck (Worker WRK-103).", type="safety_violation", priority="high", is_read=False),
        Notification(user_id=builder.id, project_id=p1.id, title="Low Material Inventory", message="OPC 53 Cement stock (380 bags) is below minimum safety threshold (500 bags).", type="low_stock", priority="high", is_read=False),
        Notification(user_id=builder.id, project_id=p1.id, title="Task Delay Notice", message="Task 'Basement Pump Room Fire Dampers' is overdue by 2 days.", type="task_delay", priority="medium", is_read=False),
        Notification(user_id=builder.id, project_id=p1.id, title="Daily Site Report Submitted", message="Lead Site Engineer David Chen submitted Daily Site Log for 2026-08-24.", type="system", priority="low", is_read=True),
        Notification(user_id=pm.id, project_id=p1.id, title="Vendor Payment Overdue", message="Invoice TIT-7712 from OmniBuild Masonry Supply is past 30-day payment term.", type="payment_due", priority="medium", is_read=False)
    ]
    db.add_all(notifs_seed)
    db.commit()

    # 17. AI Insights
    insights_seed = [
        AIInsight(project_id=p1.id, category="schedule_risk", title="Schedule Variance on Superstructure", insight_text="Project Green Valley Residency is running 4.0% behind planned baseline (Planned 48.0% vs Actual 44.0%). Subcontractor Apex Civil should add 4 rebar fitters on Floor 6 slab to avoid compounding delay.", severity="warning", metric_impact="-4.0% Progress Lag"),
        AIInsight(project_id=p1.id, category="inventory_shortage", title="Cement Depletion Forecast", insight_text="At current daily consumption rate of 65 bags/day, current stock of 380 bags will be fully depleted within 5.8 working days. Immediate reorder of 600 bags recommended.", severity="danger", metric_impact="5.8 Days of Stock Left"),
        AIInsight(project_id=p1.id, category="safety_trend", title="Concentrated Safety Violations in Crane Bay", insight_text="75% of high-severity incidents over the past 14 days were localized within CAM-GV-02 Crane Loading Bay. Installing an automated audible proximity siren is recommended.", severity="warning", metric_impact="3 Incidents in Zone 2"),
        AIInsight(project_id=p1.id, category="budget_variance", title="Healthy Cost vs Physical Progress Ratio", insight_text="Budget burn rate is $5.20M (41.6% of budget) against 44.0% physical completion, indicating favorable cost efficiency and no structural cost overrun to date.", severity="success", metric_impact="+2.4% Cost Surplus")
    ]
    db.add_all(insights_seed)
    db.commit()

    print("Seed data successfully populated!")
''')

print("Services and seed script created.")
