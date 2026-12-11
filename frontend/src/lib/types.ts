export type Severity = 'low' | 'medium' | 'high' | 'critical';
export type Status = 'needs_review' | 'needs_inspection' | 'confirmed' | 'assigned' | 'resolved' | 'closed' | 'false_positive';
/** A permission id, see backend/app/core/roles.py. */
export type Cap = string;

export interface SafetyProject {
  id: number; client_ref: string | null; code: string; name: string; client: string; location: string; project_type: string; status: string;
  start_date: string; expected_end_date: string; org_id: number | null; customer_id: number | null; progress: number; role: string; role_label: string; capabilities: Cap[]; work_zones: string[]; created_at: string;
  open_violations: number; open_by_severity: Partial<Record<Severity, number>>; cameras: number; members: number;
}
export interface SafetyConfig {
  required_ppe: string[]; hazards: string[]; restricted_zones: string[]; emergency_contacts: { name: string; phone: string; role: string }[];
  first_aid_location: string; assembly_point: string; inspection_frequency_days: number | null; severity_overrides: Record<string, Severity>;
}
export interface ProjectFull extends SafetyProject {
  organisation: Record<'client_name' | 'contractor' | 'project_manager' | 'site_engineer' | 'contact_name' | 'contact_phone' | 'contact_email', string>;
  address: { line: string; city: string; state: string; postal_code: string; country: string; lat: number | null; lng: number | null; landmark: string };
  construction: { phase: string; site_area: number | null; area_unit: string; buildings: number | null; floors: number | null; expected_workforce: number | null; working_hours: string; description: string };
  safety: SafetyConfig;
  monitoring: { confirm_frames: number; cooldown_minutes: number; sample_seconds: number; retention_days: number };
  budget?: number; invites_not_emailed?: string[];
}
export interface Meta {
  roles: { id: string; label: string; capabilities: Cap[] }[];
  severities: Severity[];
  categories: { id: string; label: string; severity: Severity; detection: 'ai' | 'manual' }[];
  ppe_items: { id: string; ai: boolean }[];
  model: { version: string; created: string };
  limits: { image_mb: number; video_mb: number; video_minutes: number; document_mb: number; private_cameras: boolean };
}
export interface Member { user_id: number; name: string; email: string | null; role: string; role_label: string; work_zones: string[]; since: string; from_org?: boolean; capabilities?: string[] }
export interface Invite { id: number; email: string; role: string; role_label: string; status: string; email_sent: boolean; email_problem: string | null; expires_at: string }
export interface MyInvite { id: number; project_name: string; location: string; invited_by: string; role_label: string; expires_at: string }
export interface Zone { name: string; severity: Severity; polygon: [number, number][] }
export interface Camera {
  id: number; project_id: number; name: string; description: string; location: string; work_zone: string | null; source_type: 'webcam' | 'rtsp' | 'http';
  stream_host: string | null; zones: Zone[]; status: 'untested' | 'online' | 'offline' | 'error'; live: boolean; status_detail: string | null;
  monitoring: boolean; last_seen_at: string | null; last_tested_at: string | null; detections_7d?: number;
}
export type Assessment = 'confirmed' | 'possible' | 'uncertain' | 'compliant';
/** The score belongs to the state. For uncertain it is the chance that the item is missing. */
export interface PpeResult { state: 'present' | 'missing' | 'uncertain'; score: number | null; reason: 'hidden' | 'unclear' | 'small' | 'dark' | 'person' | 'not_judged' | null; required: boolean }
export interface WorkerBox {
  bbox: [number, number, number, number]; score: number; id: number | null; zone: string | null; findings: string[]; confirmed: string[];
  assessment: Assessment; ppe: Record<string, PpeResult>;
}
export interface Violation {
  id: number; project_id: number; camera_id: number | null; job_id: string | null; source: 'live' | 'cctv' | 'video' | 'photo' | 'manual';
  category: string; label: string; severity: Severity; status: Status; description: string; work_zone: string | null; confidence: number | null;
  occurrences: number; boxes: { bbox: [number, number, number, number] }[]; video_offset_s: number | null; evidence_url: string | null;
  first_seen_at: string; last_seen_at: string; assigned_to: number | null; due_date: string | null; overdue: boolean; escalated: boolean; created_at: string;
  assignee?: string | null; project_name?: string; camera_name?: string | null;
}
export interface ViolationDetail extends Violation {
  upload_name: string | null; model_version: string | null; verified_frames: number | null; evidence_purged_at: string | null; reporter: string | null;
  reviewer: string | null; reviewed_at: string | null; corrective_action: string | null; resolver: string | null; resolved_at: string | null;
  resolution_notes: string | null; verifier: string | null; closed_at: string | null; actions: string[]; can_comment: boolean; can_escalate: boolean;
  events: { id: number; actor: string; action: string; from: Status | null; to: Status | null; note: string | null; attachment_url: string | null; at: string }[];
}
export interface Upload {
  id: string; project_id: number; kind: 'image' | 'video'; filename: string; size_bytes: number; status: 'queued' | 'processing' | 'done' | 'failed';
  progress: number; error: string | null; work_zone: string | null; created_at: string; finished_at: string | null; media_url?: string | null; violations?: Violation[];
  result: null | {
    people: number; findings: Record<string, number>; too_dark?: boolean; workers?: WorkerBox[]; width?: number; height?: number;
    duration_s?: number; frames_analysed?: number; sample_interval_s?: number; confirm_frames?: number; dark_share?: number; model_version?: string; frames?: [number, unknown[]][];
  };
}
export interface Inspection {
  id: number; project_id: number; project_name: string; title: string; work_zone: string | null; scheduled_for: string; assigned_to: number | null;
  assignee: string | null; status: 'scheduled' | 'completed' | 'cancelled'; overdue: boolean; passed: number; failed: number; summary: string | null;
  completed_by: string | null; completed_at: string | null; checklist: { text: string; result: 'pass' | 'fail' | 'na' | null; note: string }[];
}
export interface Row { id: number; name: string; total: number; open: number; resolved: number; overdue: number }
export interface Stats {
  from: string; to: string; interval: 'day' | 'week'; total: number; open: number; overdue: number; resolved: number; false_positives: number;
  by_severity: Record<Severity, number>; by_category: { id: string; name: string; total: number }[]; by_source: Record<string, number>;
  trend: ({ date: string; total: number } & Record<Severity, number>)[]; by_camera: Row[]; by_project: Row[]; by_assignee: Row[]; by_contractor: Row[];
  corrective: { resolved: number; median_hours_to_resolve: number | null; with_due_date: number; on_time: number };
  ai_review: { reviewed: number; confirmed: number };
  inspections?: { scheduled: number; completed: number; items_passed: number; items_failed: number };
}
export interface Dashboard {
  projects: number; active_projects: number; open: number; open_by_severity: Record<Severity, number>; needs_review: number; needs_inspection: number;
  unassigned: number; overdue: number; awaiting_verification: number; mine: number;
  cameras: { total: number; online: number; offline: number; untested: number };
  urgent: Violation[]; inspections: Inspection[];
  activity: { id: number; violation_id: number; label: string; project_name: string; actor: string; action: string; to: Status; at: string }[];
  last_30_days: Stats;
}
export interface Notice { id: number; kind: string; severity: Severity | null; title: string; body: string; project_id: number | null; org_id: number | null; link: string | null; violation_id: number | null; read: boolean; created_at: string }
