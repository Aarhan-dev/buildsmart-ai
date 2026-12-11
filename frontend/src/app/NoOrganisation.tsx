import { useState } from 'react';
import { explain, invalidate, send } from '../lib/data';
import { day } from '../lib/format';
import { CURRENCIES, guessCurrency, MODULES, myZone, ORG_KINDS } from '../lib/options';
import { navigate } from '../lib/router';
import { setOrg, useUser } from '../lib/session';
import { Elevation } from '../ui/Elevation';
import { Logo } from '../ui/icons';
import { Button, Field, Notice, Page, toast } from '../ui/kit';
import { useOrg } from './OrgContext';
import { signOut } from './Shell';
import { ThemeToggle } from '../ui/Theme';

const OrgForm = () => {
  const { org, switchTo } = useOrg(); const user = useUser();
  const [f, setF] = useState({ name: '', kind: '', location: '', currency: org?.preferences?.currency ?? guessCurrency() });
  const [busy, setBusy] = useState(false); const [error, setError] = useState('');
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const o = await send('post', '/orgs', { name: f.name, kind: f.kind, location: f.location, contact_email: user?.email ?? '', preferences: { currency: f.currency, time_zone: myZone(), modules: MODULES.map(m => m.id) } });
      setOrg(o.id); switchTo(o.id); invalidate('/orgs', '/projects'); navigate('dashboard', undefined, true);
    } catch (x) { setError(explain(x)); setBusy(false); }
  };
  return (
    <form onSubmit={save} className="space-y-4"><Field label="Organisation name"><input required minLength={2} maxLength={200} value={f.name} onChange={e => setF({ ...f, name: e.target.value })} /></Field>
      <div className="grid gap-4 sm:grid-cols-2"><Field label="Type" optional><select value={f.kind} onChange={e => setF({ ...f, kind: e.target.value })}><option value="">Choose</option>{ORG_KINDS.map(k => <option key={k}>{k}</option>)}</select></Field><Field label="City" optional><input value={f.location} onChange={e => setF({ ...f, location: e.target.value })} /></Field></div>
      <Field label="Currency"><select value={f.currency} onChange={e => setF({ ...f, currency: e.target.value })}>{CURRENCIES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></Field>
      {error && <Notice tone="error">{error}</Notice>}<Button type="submit" kind="primary" busy={busy}>Create organisation</Button></form>);
};
/** Creating another organisation keeps the current one untouched. */
export const NewOrganisation = () => <Page wide={false} title="New organisation" lead="You become its owner. Records are never shared between organisations."><div className="panel max-w-[620px] p-5 sm:p-6"><OrgForm /></div></Page>;

export const OrgInvites = () => {
  const { invites, switchTo } = useOrg();
  const [busy, setBusy] = useState(0);
  const answer = async (id: number, what: 'accept' | 'decline') => {
    setBusy(id);
    try { const r = await send('post', `/my-invites/${id}/${what}`); if (what === 'accept') { setOrg(r.org_id); switchTo(r.org_id); toast('Welcome aboard.'); } invalidate('/orgs', '/my-invites', '/projects'); } catch (e) { toast(explain(e), 'error'); } finally { setBusy(0); }
  };
  if (!invites.length) return null;
  return <div className="mb-5 space-y-2">{invites.map(i => (
    <div key={i.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-accent/25 bg-tint px-5 py-3.5"><p><strong className="font-semibold">{i.invited_by}</strong> invited you to <strong className="font-semibold">{i.organisation}</strong> as {i.role_label.toLowerCase()}.<span className="block text-[14px] text-soft">Valid until {day(i.expires_at)}</span></p>
      <span className="flex gap-2"><Button small disabled={busy === i.id} onClick={() => answer(i.id, 'decline')}>Decline</Button><Button small kind="primary" busy={busy === i.id} onClick={() => answer(i.id, 'accept')}>Join</Button></span></div>))}</div>;
};

/** Signed in, but not part of any organisation yet. */
export const NoOrganisation = () => {
  const user = useUser(); const { invites } = useOrg();
  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]"><main className="flex flex-col px-5 py-6 sm:px-10"><div className="flex items-center justify-between"><Logo /><span className="flex items-center gap-1"><ThemeToggle /><Button kind="quiet" onClick={signOut}>Sign out</Button></span></div>
      <div className="page-in mx-auto my-auto w-full max-w-[540px] py-10"><h1 className="text-[31px] leading-tight">Hello {user?.full_name.split(' ')[0]}, where do you work?</h1><p className="mb-6 mt-1.5 text-soft">{invites.length ? 'Join the organisation that invited you, or set up your own.' : `Waiting for an invitation? It appears here as soon as someone invites ${user?.email}. You can also set up your own organisation.`}</p>
        <OrgInvites /><div className="panel p-5 sm:p-6"><h2 className="mb-4 text-[19px]">Set up an organisation</h2><OrgForm /></div></div></main>
      <aside className="grid-plate hidden items-center p-12 lg:flex"><Elevation className="w-full" /></aside></div>);
};
