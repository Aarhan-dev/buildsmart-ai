import { Component, lazy, Suspense, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { NoOrganisation, NewOrganisation } from './app/NoOrganisation';
import { OrgProvider, useOrg } from './app/OrgContext';
import { SafetyProvider } from './app/SafetyContext';
import { ConnectionBanner, Shell } from './app/Shell';
import { clearCache } from './lib/data';
import { navigate, useRoute } from './lib/router';
import { useUser } from './lib/session';
import { warmUpBackend } from './services/api';
import { Mark } from './ui/icons';
import { Button, LinkButton, Loading, Notice, Page, Toasts } from './ui/kit';

const AuthScreens = lazy(() => import('./app/auth'));
const SearchPalette = lazy(() => import('./app/Search'));
const Print = lazy(() => import('./screens/Print'));
const LinkPage = lazy(() => import('./app/auth/Link').then(m => ({ default: m.LinkPage })));
const InvitePage = lazy(() => import('./app/auth/Invite').then(m => ({ default: m.InvitePage })));
const S: Record<string, React.ComponentType> = Object.fromEntries(Object.entries({
  dashboard: () => import('./screens/Dashboard'), calendar: () => import('./screens/Calendar'), tasks: () => import('./screens/Tasks'), site: () => import('./screens/Site'), materials: () => import('./screens/Materials'),
  documents: () => import('./screens/Documents'), audits: () => import('./screens/Audits'), reports: () => import('./screens/Reports'), finance: () => import('./screens/Finance'), sales: () => import('./screens/Sales'),
  customers: () => import('./screens/Customers'), contractors: () => import('./screens/Contractors'), workforce: () => import('./screens/Workforce'), people: () => import('./screens/People'), activity: () => import('./screens/Activity'),
  settings: () => import('./screens/Settings'), notifications: () => import('./screens/Notifications'), profile: () => import('./screens/Profile'),
} as Record<string, () => Promise<{ default: React.ComponentType }>>).map(([k, f]) => [k, lazy(f)]));
const Projects = lazy(() => import('./screens/Projects'));
const Project = lazy(() => import('./screens/Project'));
const Register = lazy(() => import('./screens/Register'));
const Monitoring = lazy(() => import('./screens/monitoring'));
const Violations = lazy(() => import('./screens/Violations'));
const Violation = lazy(() => import('./screens/Violation'));
const Inspections = lazy(() => import('./screens/Inspections'));
const RE_WARM_AFTER_HIDDEN_MS = 10 * 60 * 1000;

/** A screen that fails must not take the rest of the app with it. */
class Boundary extends Component<{ children: ReactNode; resetKey: string }, { failed: boolean; key: string }> {
  state = { failed: false, key: this.props.resetKey };
  static getDerivedStateFromError() { return { failed: true }; }
  static getDerivedStateFromProps(p: { resetKey: string }, s: { key: string }) { return p.resetKey !== s.key ? { failed: false, key: p.resetKey } : null; }
  componentDidCatch(e: unknown) { console.error('Screen failed:', e); }
  render() {
    return this.state.failed
      ? <Page title="This page could not be shown"><Notice tone="error">Something went wrong while showing this page. Your data is safe.</Notice><div className="mt-4"><Button kind="primary" onClick={() => window.location.reload()}>Reload</Button></div></Page>
      : this.props.children;
  }
}

const Moved = ({ to }: { to: string }) => { useEffect(() => navigate(to, undefined, true), [to]); return <Loading />; };

const Screens = () => {
  const { path, key } = useRoute();
  const [a = 'dashboard', b, c] = path;
  const view = () => {
    switch (a) {
      case 'login': case 'signup': case 'forgot': return <S.dashboard />;
      case 'projects': return b === 'new' ? <Register /> : b ? <Project key={b} id={Number(b)} tab={c} /> : <Projects />;
      case 'organisations': return <NewOrganisation />;
      case 'monitoring': return <Monitoring tab={b} id={c} />;
      // Addresses from before live cameras, photos and videos became one section. They still stand in emails and bookmarks.
      case 'cameras': return <Moved to={`monitoring/live${b ? `/${b}` : ''}`} />;
      case 'media': return <Moved to={`monitoring/photos${b ? `/${b}` : ''}`} />;
      case 'violations': return b ? <Violation id={Number(b)} /> : <Violations />;
      case 'inspections': return <Inspections id={b ? Number(b) : undefined} />;
      case 'team': return <S.people />;
      default: { const Screen = S[a]; return Screen ? <Screen /> : <Page title="Page not found"><p className="text-soft">This address does not exist.</p><LinkButton kind="primary" className="mt-4" href="#/dashboard">Go to the dashboard</LinkButton></Page>; }
    }
  };
  return <Boundary resetKey={key}><Suspense fallback={<div className="mx-auto max-w-[1480px] px-4 pt-7 sm:px-7"><Loading /></div>}>{view()}</Suspense></Boundary>;
};

const Splash = ({ children }: { children?: ReactNode }) => <div className="grid min-h-dvh place-items-center bg-page p-6"><div className="text-center"><span className="inline-block animate-pulse"><Mark size={46} /></span>{children}<span role="status" className="sr-only">Loading</span></div></div>;

const Inside = () => {
  const { org, ready, error, reload } = useOrg();
  const { path } = useRoute();
  const [search, setSearch] = useState(false);
  useEffect(() => {
    const open = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setSearch(v => !v); } };
    window.addEventListener('keydown', open); return () => window.removeEventListener('keydown', open);
  }, []);
  if (path[0] === 'invite' && path[1]) return <InvitePage token={path[1]} />;
  if (!ready) return <><ConnectionBanner /><Splash>{error && <Notice tone="error" onRetry={reload} className="mt-5 text-left">{error}</Notice>}</Splash></>;
  if (!org) return <NoOrganisation />;
  return (
    <SafetyProvider key={org.id}>
      {path[0] === 'print' ? <Print kind={path[1]} id={Number(path[2])} /> : <Shell onSearch={() => setSearch(true)}><Screens /></Shell>}
      {search && <Suspense fallback={null}><SearchPalette onClose={() => setSearch(false)} /></Suspense>}
    </SafetyProvider>);
};

export default function App() {
  const user = useUser();
  // One request wakes a sleeping server while the person is still reading or typing.
  useEffect(() => {
    warmUpBackend();
    let hiddenAt = 0;
    const seen = () => { if (document.visibilityState === 'hidden') hiddenAt = Date.now(); else if (hiddenAt && Date.now() - hiddenAt > RE_WARM_AFTER_HIDDEN_MS) warmUpBackend(); };
    document.addEventListener('visibilitychange', seen); return () => document.removeEventListener('visibilitychange', seen);
  }, []);
  useEffect(() => { if (!user) clearCache(); }, [user]);
  const link = useRoute().path[0] === 'link';  // may belong to someone other than the person signed in
  return <Suspense fallback={<Splash />}>{link ? <><ConnectionBanner /><LinkPage /></> : user ? <OrgProvider key={user.id}><Inside /></OrgProvider> : <><ConnectionBanner /><AuthScreens /></>}<Toasts /></Suspense>;
}
