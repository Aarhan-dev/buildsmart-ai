import { useState } from 'react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { explain, invalidate, send } from '../lib/data';
import { CURRENCIES, DATE_FORMATS, MODULES, myZone, ORG_KINDS, SIZES, SPECIALISATIONS, zones } from '../lib/options';
import { href, useRoute } from '../lib/router';
import { Button, Check, Choices, Field, Notice, Page, Tabs, toast } from '../ui/kit';

export default function SettingsScreen() {
  const { org, can } = useOrg(); const url = useOrgUrl(); const { path } = useRoute(); const tab = ['areas', 'formats'].includes(path[1]) ? path[1] : 'profile';
  const [f, setF] = useState(() => ({ ...org!, preferences: { ...org!.preferences, time_zone: org!.preferences.time_zone || myZone(), modules: org!.preferences.modules.length ? org!.preferences.modules : MODULES.map(m => m.id) } }));
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  if (!can('settings.manage')) return <Page wide={false} title="Settings"><Notice tone="warn">Only an owner or administrator can change the organisation's settings.</Notice></Page>;
  const set = (c: object) => setF(x => ({ ...x, ...c })); const pref = (c: object) => setF(x => ({ ...x, preferences: { ...x.preferences, ...c } })); const p = f.preferences;
  const text = (k: 'name' | 'location' | 'country' | 'website' | 'contact_email' | 'contact_phone' | 'tax_id') => ({ value: f[k] ?? '', onChange: (e: any) => set({ [k]: e.target.value }) });
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try { const { name, kind, specialisation, size, country, location, website, contact_email, contact_phone, tax_id, preferences } = f; await send('patch', url('')!.replace(/\/$/, ''), { name, kind, specialisation, size, country, location, website, contact_email, contact_phone, tax_id, preferences }); invalidate('/orgs'); toast('Settings saved.'); } catch (x) { setError(explain(x)); } finally { setBusy(false); }
  };
  const again = () => send('put', url('onboarding')!, { dismissed: false }).then(() => { invalidate('/orgs/'); toast('The setup list is back on the dashboard.'); }).catch(e => toast(explain(e), 'error'));
  const choice = (list: string[]) => <><option value="">Not set</option>{list.map(k => <option key={k}>{k}</option>)}</>;
  return (
    <Page wide={false} title="Settings" lead={org?.name} tabs={<Tabs value={tab} items={[{ id: 'profile', label: 'Organisation', href: href('settings') }, { id: 'areas', label: 'Areas in use', href: href('settings/areas') }, { id: 'formats', label: 'Currency and formats', href: href('settings/formats') }]} />}>
      <form onSubmit={save} className="panel"><div className="p-5 sm:p-6">
        {tab === 'profile' && <div className="grid gap-x-5 gap-y-4 sm:grid-cols-2"><Field label="Name" className="sm:col-span-2"><input required minLength={2} maxLength={200} {...text('name')} /></Field><Field label="Type"><select value={f.kind} onChange={e => set({ kind: e.target.value })}>{choice(ORG_KINDS)}</select></Field><Field label="Specialisation"><select value={f.specialisation} onChange={e => set({ specialisation: e.target.value })}>{choice(SPECIALISATIONS)}</select></Field><Field label="People"><select value={f.size} onChange={e => set({ size: e.target.value })}>{choice(SIZES)}</select></Field><Field label="Tax number" hint="Printed on invoices and orders."><input maxLength={60} {...text('tax_id')} /></Field><Field label="Address or city" hint="Printed on invoices and orders."><input maxLength={200} {...text('location')} /></Field><Field label="Country"><input maxLength={80} {...text('country')} /></Field><Field label="Contact email"><input type="email" {...text('contact_email')} /></Field><Field label="Contact phone"><input type="tel" maxLength={40} {...text('contact_phone')} /></Field><Field label="Website" optional className="sm:col-span-2"><input maxLength={300} placeholder="example.com" {...text('website')} /></Field></div>}
        {tab === 'areas' && <><p className="mb-4 text-soft">Areas you switch off disappear from everyone's menu. Nothing is deleted.</p><Choices label="Areas" value={p.modules} options={MODULES} onChange={m => m !== 'projects' && pref({ modules: p.modules.includes(m) ? p.modules.filter(x => x !== m) : [...p.modules, m] })} /></>}
        {tab === 'formats' && <div className="grid gap-x-5 gap-y-4 sm:grid-cols-2"><Field label="Currency" hint="Changes how amounts are written. It does not convert them."><select value={p.currency} onChange={e => pref({ currency: e.target.value })}>{[...CURRENCIES, ...(CURRENCIES.some(c => c[0] === p.currency) ? [] : [[p.currency, p.currency] as [string, string]])].map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></Field><Field label="Time zone"><select value={p.time_zone} onChange={e => pref({ time_zone: e.target.value })}>{[...new Set([p.time_zone, ...zones()])].map(z => <option key={z}>{z}</option>)}</select></Field><Field label="Dates"><select value={p.date_format} onChange={e => pref({ date_format: e.target.value })}>{DATE_FORMATS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></Field><Field label="Units"><select value={p.units} onChange={e => pref({ units: e.target.value })}><option value="metric">Metric</option><option value="imperial">Imperial</option></select></Field><div className="sm:col-span-2"><Check checked={p.notify_email} onChange={notify_email => pref({ notify_email })}>Also send important notifications by email</Check></div></div>}
        {error && <Notice tone="error" className="mt-4">{error}</Notice>}</div>
        <div className="flex items-center justify-between gap-3 border-t border-line px-5 py-3.5 sm:px-6"><button type="button" onClick={again} className="text-[14px] font-semibold text-accent hover:underline">Show the setup list again</button><Button type="submit" kind="primary" busy={busy}>Save settings</Button></div></form>
    </Page>);
}
