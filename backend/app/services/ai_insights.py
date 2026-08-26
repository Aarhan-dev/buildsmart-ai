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
