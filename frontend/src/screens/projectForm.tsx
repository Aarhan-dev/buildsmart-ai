import { useState } from 'react';
import { useSafety } from '../app/SafetyContext';
import type { ProjectFull, SafetyConfig, Severity } from '../lib/types';
import { Pictogram } from '../ui/icons';
import { Button, Check, cx, Field, SEVERITY_LABEL } from '../ui/kit';

/** Form sections shared by registration and project settings. */
export type ProjectForm = Pick<ProjectFull, 'name' | 'code' | 'project_type' | 'status' | 'start_date' | 'expected_end_date' | 'organisation' | 'address' | 'work_zones' | 'construction' | 'safety' | 'monitoring'> & { budget: number };
export type Errors = Record<string, string>;
export interface StepProps { f: ProjectForm; set: (change: Partial<ProjectForm>) => void; errors: Errors }

export const blank = (): ProjectForm => ({
  name: '', code: '', project_type: 'Residential', status: 'active', start_date: new Date().toLocaleDateString('sv'), expected_end_date: '', budget: 0,
  organisation: { client_name: '', contractor: '', project_manager: '', site_engineer: '', contact_name: '', contact_phone: '', contact_email: '' },
  address: { line: '', city: '', state: '', postal_code: '', country: '', lat: null, lng: null, landmark: '' }, work_zones: [],
  construction: { phase: '', site_area: null, area_unit: 'sqm', buildings: null, floors: null, expected_workforce: null, working_hours: '', description: '' },
  safety: { required_ppe: ['helmet', 'vest'], hazards: [], restricted_zones: [], emergency_contacts: [], first_aid_location: '', assembly_point: '', inspection_frequency_days: 7, severity_overrides: {} },
  monitoring: { confirm_frames: 3, cooldown_minutes: 10, sample_seconds: 1, retention_days: 365 },
});

const TYPES = ['Residential', 'Commercial', 'Mixed use', 'Industrial', 'Infrastructure', 'Renovation', 'Other'];
const PHASES = ['Pre-construction', 'Excavation', 'Foundation', 'Structure', 'Envelope and facade', 'Services (MEP)', 'Finishing', 'Handover'];
export const HAZARDS = ['Work at height', 'Excavation', 'Lifting operations', 'Moving machinery', 'Live electrical work', 'Hot work', 'Confined spaces', 'Hazardous substances', 'Public access nearby'];
const PPE_LABEL: Record<string, string> = { helmet: 'Helmet', vest: 'High-visibility vest', gloves: 'Gloves', goggles: 'Eye protection', boots: 'Safety boots' };
const num = (v: string) => v === '' ? null : Number(v);
const grid = 'grid gap-4 sm:grid-cols-2';

export const BasicFields: React.FC<StepProps & { editing?: boolean }> = ({ f, set, errors, editing }) => {
  const org = (k: keyof ProjectForm['organisation']) => ({ value: f.organisation[k], onChange: (e: any) => set({ organisation: { ...f.organisation, [k]: e.target.value } }) });
  return (
    <div className="space-y-4">
      <div className={grid}>
        <Field label="Project name" error={errors.name}><input value={f.name} maxLength={200} onChange={e => set({ name: e.target.value })} autoComplete="off" /></Field>
        {!editing && <Field label="Project code" optional hint="Leave empty and we will create one." error={errors.code}><input value={f.code} maxLength={50} onChange={e => set({ code: e.target.value })} autoComplete="off" /></Field>}
        <Field label="Project type"><select value={f.project_type} onChange={e => set({ project_type: e.target.value })}>{[...new Set([...TYPES, f.project_type])].map(t => <option key={t}>{t}</option>)}</select></Field>
        <Field label="Status"><select value={f.status} onChange={e => set({ status: e.target.value })}><option value="planning">Planning</option><option value="active">Active</option><option value="on_hold">On hold</option><option value="completed">Completed</option></select></Field>
        <Field label="Start date" error={errors.start_date}><input type="date" value={f.start_date} onChange={e => set({ start_date: e.target.value })} /></Field>
        <Field label="Expected completion" error={errors.expected_end_date}><input type="date" min={f.start_date} value={f.expected_end_date} onChange={e => set({ expected_end_date: e.target.value })} /></Field>
        <Field label="Client or developer" optional><input {...org('client_name')} maxLength={200} /></Field>
        <Field label="Main contractor" optional><input {...org('contractor')} maxLength={200} /></Field>
        <Field label="Project manager" optional><input {...org('project_manager')} maxLength={200} /></Field>
        <Field label="Site engineer" optional><input {...org('site_engineer')} maxLength={200} /></Field>
      </div>
      <h3 className="pt-2 text-[17px]">Site contact</h3>
      <div className="grid gap-4 sm:grid-cols-3">
        <Field label="Name" optional><input {...org('contact_name')} maxLength={200} /></Field>
        <Field label="Phone" optional><input type="tel" {...org('contact_phone')} maxLength={40} /></Field>
        <Field label="Email" optional error={errors.contact_email}><input type="email" {...org('contact_email')} maxLength={255} /></Field>
      </div>
    </div>);
};

export const ListEditor: React.FC<{ label: string; placeholder: string; items: string[]; onChange: (v: string[]) => void; hint?: string; suggestions?: string[] }> = ({ label, placeholder, items, onChange, hint, suggestions = [] }) => {
  const [text, setText] = useState('');
  const add = (value: string) => { const v = value.trim(); if (v && !items.some(i => i.toLowerCase() === v.toLowerCase())) onChange([...items, v]); setText(''); };
  const open = suggestions.filter(s => !items.includes(s));
  return (
    <div>
      <div className="flex items-end gap-2"><Field label={label} hint={hint} className="flex-1"><input value={text} maxLength={120} placeholder={placeholder} onChange={e => setText(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); add(text); } }} onBlur={() => add(text)} /></Field>{!hint && <Button onClick={() => add(text)}>Add</Button>}</div>
      {open.length > 0 && <p className="mt-2 flex flex-wrap gap-1.5">{open.map(s => <button key={s} type="button" onClick={() => add(s)} className="rounded-full border border-line-strong px-2.5 py-0.5 text-[14px] hover:border-accent hover:text-accent">+ {s}</button>)}</p>}
      {items.length > 0 && <ul className="mt-2.5 divide-y divide-line border-y border-line">{items.map(i => <li key={i} className="flex items-center justify-between py-1.5">{i}<Button kind="quiet" small aria-label={`Remove ${i}`} onClick={() => onChange(items.filter(x => x !== i))}>Remove</Button></li>)}</ul>}
    </div>);
};

export const LocationFields: React.FC<StepProps> = ({ f, set, errors }) => {
  const [locating, setLocating] = useState('');
  const a = (k: keyof ProjectForm['address']) => ({ value: (f.address[k] ?? '') as string, onChange: (e: any) => set({ address: { ...f.address, [k]: e.target.value } }) });
  const locate = () => {
    if (!navigator.geolocation) { setLocating('This browser cannot read your position. Enter the coordinates by hand.'); return; }
    setLocating('Reading your position.');
    navigator.geolocation.getCurrentPosition(p => { set({ address: { ...f.address, lat: +p.coords.latitude.toFixed(6), lng: +p.coords.longitude.toFixed(6) } }); setLocating(''); },
      () => setLocating('Your position could not be read. Enter the coordinates by hand.'), { timeout: 10_000 });
  };
  return (
    <div className="space-y-4">
      <Field label="Site address" error={errors.address}><input {...a('line')} maxLength={300} autoComplete="street-address" /></Field>
      <div className={grid}>
        <Field label="City" error={errors.city}><input {...a('city')} maxLength={120} /></Field><Field label="State or region" optional><input {...a('state')} maxLength={120} /></Field>
        <Field label="Postal code" optional><input {...a('postal_code')} maxLength={20} /></Field><Field label="Country" optional><input {...a('country')} maxLength={80} /></Field>
        <Field label="Latitude" optional error={errors.lat}><input type="number" step="any" min={-90} max={90} value={f.address.lat ?? ''} onChange={e => set({ address: { ...f.address, lat: num(e.target.value) } })} /></Field>
        <Field label="Longitude" optional error={errors.lng}><input type="number" step="any" min={-180} max={180} value={f.address.lng ?? ''} onChange={e => set({ address: { ...f.address, lng: num(e.target.value) } })} /></Field>
      </div>
      <p className="flex flex-wrap items-center gap-3"><Button small onClick={locate}>I am on site: use my position</Button>{locating && <span role="status" className="text-[14px] text-soft">{locating}</span>}{f.address.lat !== null && f.address.lng !== null && <a target="_blank" rel="noreferrer" className="text-[14px] text-accent underline" href={`https://www.openstreetmap.org/?mlat=${f.address.lat}&mlon=${f.address.lng}#map=17/${f.address.lat}/${f.address.lng}`}>Check on a map</a>}</p>
      <ListEditor label="Work zones" placeholder="Tower A" items={f.work_zones} onChange={work_zones => set({ work_zones })} />
      <p className="text-[14px] text-soft">Zones are the parts of the site you want to tell apart in violations, inspections and reports.</p>
    </div>);
};

export const ConstructionFields: React.FC<StepProps> = ({ f, set }) => {
  const c = f.construction; const up = (v: Partial<typeof c>) => set({ construction: { ...c, ...v } });
  const building = !['Infrastructure'].includes(f.project_type);
  return (
    <div className="space-y-4">
      <div className={grid}>
        <Field label="Current phase" optional><select value={c.phase} onChange={e => up({ phase: e.target.value })}><option value="">Not specified</option>{PHASES.map(p => <option key={p}>{p}</option>)}</select></Field>
        <Field label="Working hours" optional><input placeholder="Mon to Sat, 08:00 to 18:00" maxLength={80} value={c.working_hours} onChange={e => up({ working_hours: e.target.value })} /></Field>
        <div className="flex items-end gap-2"><Field label="Site area" optional className="flex-1"><input type="number" min={0} step="any" value={c.site_area ?? ''} onChange={e => up({ site_area: num(e.target.value) })} /></Field><select aria-label="Unit of area" value={c.area_unit} onChange={e => up({ area_unit: e.target.value })} className="field w-28"><option value="sqm">m²</option><option value="sqft">sq ft</option><option value="acre">acres</option><option value="hectare">hectares</option></select></div>
        <Field label="Expected workforce" optional hint="People on site on a busy day."><input type="number" min={0} value={c.expected_workforce ?? ''} onChange={e => up({ expected_workforce: num(e.target.value) })} /></Field>
        {building && <><Field label="Number of buildings" optional><input type="number" min={0} max={1000} value={c.buildings ?? ''} onChange={e => up({ buildings: num(e.target.value) })} /></Field><Field label="Floors in the tallest building" optional><input type="number" min={0} max={300} value={c.floors ?? ''} onChange={e => up({ floors: num(e.target.value) })} /></Field></>}
      </div>
      <Field label="Description" optional><textarea rows={3} maxLength={4000} value={c.description} onChange={e => up({ description: e.target.value })} /></Field>
    </div>);
};

export const SafetyFields: React.FC<StepProps & { detection?: boolean }> = ({ f, set, errors, detection }) => {
  const { meta } = useSafety();
  const s = f.safety; const up = (v: Partial<SafetyConfig>) => set({ safety: { ...s, ...v } });
  const toggle = (list: string[], v: string) => list.includes(v) ? list.filter(x => x !== v) : [...list, v];
  const [more, setMore] = useState(false);
  const contacts = s.emergency_contacts;
  return (
    <div className="space-y-6">
      <fieldset><legend className="font-medium">Protective equipment everyone must wear</legend><p className="text-[14px] text-soft">The cameras only raise violations for equipment selected here.</p>
        <div className="mt-2.5 grid gap-2 sm:grid-cols-2">{(meta?.ppe_items ?? []).map(({ id, ai }) => { const on = s.required_ppe.includes(id); return (
          <label key={id} className={cx('flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-2.5 focus-within:outline-2 focus-within:outline-accent', on ? 'border-accent bg-tint' : 'border-line-strong hover:bg-sunken')}><input type="checkbox" className="sr-only" checked={on} onChange={() => up({ required_ppe: toggle(s.required_ppe, id) })} /><Pictogram name={id} size={34} muted={!on} /><span><span className="block font-semibold">{PPE_LABEL[id]}</span><span className="block text-[13.5px] text-soft">{!ai ? 'Manual checks only: not reliable on camera' : ['gloves', 'goggles'].includes(id) ? 'Checked on camera at close range' : 'Checked on camera'}</span></span></label>); })}</div></fieldset>
      <fieldset><legend className="font-medium">Hazards on this site</legend><div className="mt-2 grid gap-x-4 gap-y-1.5 sm:grid-cols-2">{HAZARDS.map(h => <Check key={h} checked={s.hazards.includes(h)} onChange={() => up({ hazards: toggle(s.hazards, h) })}>{h}</Check>)}</div></fieldset>
      <div><ListEditor label="Restricted areas" placeholder="Crane swing area" items={s.restricted_zones} onChange={restricted_zones => up({ restricted_zones })} /><p className="mt-1.5 text-[14px] text-soft">To have a camera watch an area, draw it on the camera picture after you add the camera.</p></div>
      <div><h3 className="text-[17px]">Emergency contacts</h3>{contacts.map((c, i) => <div key={i} className="mt-2 grid gap-2 sm:grid-cols-[1fr_1fr_1fr_auto] sm:items-end">{(['name', 'role', 'phone'] as const).map(k => <Field key={k} label={{ name: 'Name', role: 'Role', phone: 'Phone' }[k]} optional={k === 'role'} error={k !== 'role' ? errors[`contact${i}${k}`] : undefined}><input type={k === 'phone' ? 'tel' : 'text'} value={c[k]} onChange={e => up({ emergency_contacts: contacts.map((x, j) => j === i ? { ...x, [k]: e.target.value } : x) })} /></Field>)}<Button kind="quiet" onClick={() => up({ emergency_contacts: contacts.filter((_, j) => j !== i) })}>Remove</Button></div>)}
        <Button small className="mt-2" onClick={() => up({ emergency_contacts: [...contacts, { name: '', phone: '', role: '' }] })}>Add a contact</Button></div>
      <div className="grid gap-4 sm:grid-cols-3"><Field label="First aid point" optional><input maxLength={200} value={s.first_aid_location} onChange={e => up({ first_aid_location: e.target.value })} /></Field><Field label="Assembly point" optional><input maxLength={200} value={s.assembly_point} onChange={e => up({ assembly_point: e.target.value })} /></Field><Field label="Inspect every (days)" error={errors.inspection}><input type="number" min={1} max={365} value={s.inspection_frequency_days ?? ''} onChange={e => up({ inspection_frequency_days: num(e.target.value) })} /></Field></div>
      <div><button type="button" aria-expanded={more || detection} onClick={() => setMore(v => !v)} className={cx('font-medium text-accent hover:underline', detection && 'hidden')}>{more ? 'Hide' : 'Show'} severity and detection settings</button>
        {(more || detection) && <div className="mt-3 space-y-5 rounded-lg border border-line bg-sunken p-4">
          <div><p className="mb-2 font-medium">Severity of automatic findings</p><div className="grid gap-3 sm:grid-cols-2">{meta?.categories.filter(c => c.detection === 'ai').map(c => <Field key={c.id} label={c.label}><select value={s.severity_overrides[c.id] ?? c.severity} onChange={e => { const o = { ...s.severity_overrides }; if (e.target.value === c.severity) delete o[c.id]; else o[c.id] = e.target.value as Severity; up({ severity_overrides: o }); }}>{(['critical', 'high', 'medium', 'low'] as Severity[]).map(x => <option key={x} value={x}>{SEVERITY_LABEL[x]}</option>)}</select></Field>)}</div></div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Frames that must agree" hint="More frames mean fewer false alarms and slower alerts."><input type="number" min={2} max={10} value={f.monitoring.confirm_frames} onChange={e => set({ monitoring: { ...f.monitoring, confirm_frames: Number(e.target.value) } })} /></Field>
            <Field label="Same finding again after (minutes)" hint="Until then, repeats extend the existing record."><input type="number" min={1} max={240} value={f.monitoring.cooldown_minutes} onChange={e => set({ monitoring: { ...f.monitoring, cooldown_minutes: Number(e.target.value) } })} /></Field>
            <Field label="Check a frame every (seconds)" hint="For IP cameras and video."><input type="number" min={0.5} max={30} step={0.5} value={f.monitoring.sample_seconds} onChange={e => set({ monitoring: { ...f.monitoring, sample_seconds: Number(e.target.value) } })} /></Field>
            <Field label="Keep images for (days)" hint="Applies to closed records. The record itself is kept."><input type="number" min={7} max={3650} value={f.monitoring.retention_days} onChange={e => set({ monitoring: { ...f.monitoring, retention_days: Number(e.target.value) } })} /></Field></div>
        </div>}</div>
    </div>);
};

export function check(step: 'basic' | 'location' | 'construction' | 'safety', f: ProjectForm): Errors {
  const e: Errors = {};
  if (step === 'basic') {
    if (f.name.trim().length < 2) e.name = 'Enter a project name.';
    if (!f.start_date) e.start_date = 'Choose a start date.';
    if (!f.expected_end_date) e.expected_end_date = 'Choose the expected completion date.';
    else if (f.expected_end_date < f.start_date) e.expected_end_date = 'This is before the start date.';
    if (f.organisation.contact_email && !/^\S+@\S+\.\S+$/.test(f.organisation.contact_email)) e.contact_email = 'Enter a valid email address.';
  }
  if (step === 'location') {
    if (!f.address.line.trim()) e.address = 'Enter the site address.';
    if (!f.address.city.trim()) e.city = 'Enter the city.';
    if ((f.address.lat === null) !== (f.address.lng === null)) e[f.address.lat === null ? 'lat' : 'lng'] = 'Enter both coordinates or neither.';
  }
  if (step === 'safety') {
    f.safety.emergency_contacts.forEach((c, i) => { if (!c.name.trim()) e[`contact${i}name`] = 'Enter a name.'; if (c.phone.trim().length < 3) e[`contact${i}phone`] = 'Enter a phone number.'; });
    if (!f.safety.inspection_frequency_days) e.inspection = 'Enter a number of days.';
  }
  return e;
}
