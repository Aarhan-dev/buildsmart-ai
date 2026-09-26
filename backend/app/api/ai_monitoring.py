import json
import uuid
import os
import shutil
from typing import List, Optional, Union
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body, UploadFile, File
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import (
    Camera, RestrictedZone, AIDetection, Incident, Notification, Project, Worker
)
from backend.app.schemas.schemas import (
    CameraCreate, CameraResponse, RestrictedZoneCreate, RestrictedZoneResponse,
    IncidentResponse, IncidentUpdate, AIDetectionResponse
)
from backend.app.services.ai_vision import AIVisionEngine

router = APIRouter(prefix="/ai-monitoring", tags=["AI Site Monitoring & Computer Vision"])

@router.get("/cameras", response_model=List[CameraResponse])
def list_cameras(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Camera)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Camera.project_id == num_pid) | (Camera.project_id == clean_pid))
        except Exception:
            q = q.filter(Camera.project_id == clean_pid)
    return q.all()

@router.post("/cameras", response_model=CameraResponse)
def create_camera(cam_in: CameraCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    cam = Camera(**cam_in.model_dump())
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return cam

@router.get("/zones", response_model=List[RestrictedZoneResponse])
def list_zones(camera_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(RestrictedZone)
    if camera_id:
        q = q.filter(RestrictedZone.camera_id == camera_id)
    return q.all()

@router.post("/zones", response_model=RestrictedZoneResponse)
def create_zone(zone_in: RestrictedZoneCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    zone = RestrictedZone(**zone_in.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone

@router.delete("/zones/{zone_id}")
def delete_zone(zone_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    z = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not z:
        raise HTTPException(status_code=404, detail="Zone not found")
    db.delete(z)
    db.commit()
    return {"message": "Restricted zone removed"}

@router.post("/process-stream/{camera_id}")
def process_stream_frame(
    camera_id: int,
    force_violation: bool = False,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Executes AI computer-vision inference for a camera stream.
    Detects workers, verifies PPE (helmets, vests), checks restricted zone bounds,
    and logs safety incidents automatically.
    """
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
        
    zones = db.query(RestrictedZone).filter(RestrictedZone.camera_id == camera_id, RestrictedZone.is_active == True).all()
    formatted_zones = []
    for z in zones:
        try:
            poly = json.loads(z.polygon_coords)
            formatted_zones.append({"name": z.zone_name, "severity": z.severity, "polygon": poly})
        except Exception:
            continue
            
    result = AIVisionEngine.detect_ppe_and_zones(
        camera_id=camera_id,
        restricted_zones=formatted_zones,
        num_workers_hint=4,
        force_violation=force_violation
    )
    
    # Store incidents and notifications if violations occurred
    for v in result.get("violations", []):
        inc_code = f"INC-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"
        inc = Incident(
            incident_code=inc_code,
            project_id=camera.project_id,
            camera_id=camera.id,
            type=v["type"],
            severity=v["severity"],
            timestamp=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            snapshot_url="https://images.unsplash.com/photo-1504307651254-35680f356dfd?w=600&auto=format&fit=crop&q=80",
            description=v["description"],
            status="new",
            assigned_to="Lead Safety Supervisor"
        )
        db.add(inc)
        
        # In-app notification
        notif = Notification(
            project_id=camera.project_id,
            title=f"AI Safety Violation: {v['type'].replace('_', ' ').title()}",
            message=v["description"],
            type="safety_violation",
            priority="high" if v["severity"] in ["high", "critical"] else "medium",
            is_read=False
        )
        db.add(notif)
        
    db.commit()
    return result


@router.post("/analyze-image/{camera_id}")
async def analyze_image(
    camera_id: int,
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Analyze an uploaded construction-site image using the trained YOLO PPE model.
    """

    camera = db.query(Camera).filter(Camera.id == camera_id).first()

    if not camera:
        raise HTTPException(
            status_code=404,
            detail="Camera not found"
        )

    zones = (
        db.query(RestrictedZone)
        .filter(
            RestrictedZone.camera_id == camera_id,
            RestrictedZone.is_active == True
        )
        .all()
    )

    formatted_zones = []

    for z in zones:
        try:
            poly = json.loads(z.polygon_coords)

            formatted_zones.append({
                "name": z.zone_name,
                "severity": z.severity,
                "polygon": poly
            })

        except Exception:
            continue

    upload_dir = os.path.join(settings.UPLOAD_PATH, "ai_monitoring")
    os.makedirs(upload_dir, exist_ok=True)

    safe_filename = os.path.basename(image.filename or "frame.jpg")
    unique_name = f"{uuid.uuid4().hex}_{safe_filename}"
    file_path = os.path.join(upload_dir, unique_name)
    web_url = f"/uploads/ai_monitoring/{unique_name}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(image.file, buffer)

    try:

        result = AIVisionEngine.analyze_image(
            image_path=file_path,
            camera_id=camera_id,
            restricted_zones=formatted_zones
        )

        for detection in result.get("detections", []):

            ai_detection = AIDetection(
                camera_id=camera_id,
                timestamp=datetime.utcnow(),
                frame_image_url=web_url,
                worker_track_id=detection["worker_track_id"],
                bbox=json.dumps(detection["bbox"]),
                has_helmet=detection["has_helmet"],
                has_vest=detection["has_vest"],
                has_gloves=detection["has_gloves"],
                has_boots=detection["has_boots"],
                in_restricted_zone=detection["in_restricted_zone"],
                confidence=detection["confidence"]
            )

            db.add(ai_detection)

        for violation in result.get("violations", []):

            inc_code = (
                f"INC-{datetime.utcnow().strftime('%Y%m%d')}-"
                f"{uuid.uuid4().hex[:4].upper()}"
            )

            incident = Incident(
                incident_code=inc_code,
                project_id=camera.project_id,
                camera_id=camera.id,
                type=violation["type"],
                severity=violation["severity"],
                timestamp=datetime.utcnow().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                snapshot_url=web_url,
                description=violation["description"],
                status="new",
                assigned_to="Lead Safety Supervisor"
            )

            db.add(incident)

            notification = Notification(
                project_id=camera.project_id,
                title=(
                    "AI Safety Violation: "
                    f"{violation['type'].replace('_', ' ').title()}"
                ),
                message=violation["description"],
                type="safety_violation",
                priority=(
                    "high"
                    if violation["severity"] in ["high", "critical"]
                    else "medium"
                ),
                is_read=False
            )

            db.add(notification)

        db.commit()

        return {
            "success": True,
            "filename": safe_filename,
            **result
        }

    except Exception as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"AI image analysis failed: {str(e)}"
        )

@router.get("/incidents", response_model=List[IncidentResponse])
def list_incidents(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Incident)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Incident.project_id == num_pid) | (Incident.project_id == clean_pid))
        except Exception:
            q = q.filter(Incident.project_id == clean_pid)
    return q.order_by(Incident.id.desc()).all()

@router.put("/incidents/{incident_id}", response_model=IncidentResponse)
def update_incident(incident_id: int, inc_up: IncidentUpdate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    for k, v in inc_up.model_dump(exclude_unset=True).items():
        setattr(inc, k, v)
    db.commit()
    db.refresh(inc)
    return inc

@router.get("/safety-dashboard")
def get_safety_dashboard(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Incident)
    cam_q = db.query(Camera)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Incident.project_id == num_pid) | (Incident.project_id == clean_pid))
            cam_q = cam_q.filter((Camera.project_id == num_pid) | (Camera.project_id == clean_pid))
        except Exception:
            q = q.filter(Incident.project_id == clean_pid)
            cam_q = cam_q.filter(Camera.project_id == clean_pid)
    incidents = q.all()
    
    open_incidents = [i for i in incidents if i.status != "resolved"]
    critical = sum(1 for i in open_incidents if i.severity == "critical")
    high = sum(1 for i in open_incidents if i.severity == "high")
    
    safety_score = max(50, 100 - (len(open_incidents) * 4) - (critical * 8))
    
    # Categorization
    breakdown = {}
    for i in incidents:
        breakdown[i.type] = breakdown.get(i.type, 0) + 1
        
    cameras = cam_q.all()
    online_cams = sum(1 for c in cameras if c.status == "online")
    
    return {
        "safety_score": safety_score,
        "total_incidents": len(incidents),
        "open_incidents": len(open_incidents),
        "critical_incidents": critical,
        "high_priority": high,
        "cameras_online": f"{online_cams}/{len(cameras)}",
        "ppe_compliance_rate": round(max(78.0, 96.0 - (len(open_incidents) * 1.5)), 1),
        "category_breakdown": [{"type": k.replace("_", " ").title(), "count": v} for k, v in breakdown.items()],
        "recent_incidents": incidents[:6]
    }
