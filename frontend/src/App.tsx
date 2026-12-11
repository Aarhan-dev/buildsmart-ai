import { Component, lazy, Suspense, useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { BuilderDataProvider, useBuilderData } from './context/BuilderDataContext';
import { ConnectionStatusBanner } from './components/common/ConnectionStatusBanner';
import { SafetyProvider, useSafety } from './app/SafetyContext';
import { Shell } from './app/Shell';
import { warmUpBackend } from './services/api';
import { clearCache } from './lib/data';
import { navigate, useRoute } from './lib/router';
import { Button, Empty, LinkButton, Loading, Notice, Page } from './ui/kit';

const AuthScreen = lazy(() => import('./app/AuthScreen').then(m => ({ default: m.AuthScreen })));
const LinkScreen = lazy(() => import('./app/AuthScreen').then(m => ({ default: m.LinkScreen })));
const GlobalSearchModal = lazy(() => import('./components/common/GlobalSearchModal').then(m => ({ default: m.GlobalSearchModal })));

const DashboardScreen = lazy(() => import('./screens/Dashboard'));
const ProjectsScreen = lazy(() => import('./screens/Projects'));
const ProjectScreen = lazy(() => import('./screens/Project'));
const RegisterScreen = lazy(() => import('./screens/Register'));
const CamerasScreen = lazy(() => import('./screens/Cameras'));
const MonitorScreen = lazy(() => import('./screens/Monitor'));
const MediaScreen = lazy(() => import('./screens/Media'));
const ViolationsScreen = lazy(() => import('./screens/Violations'));
const ViolationScreen = lazy(() => import('./screens/Violation'));
const InspectionsScreen = lazy(() => import('./screens/Inspections'));
const ReportsScreen = lazy(() => import('./screens/Reports'));
const NotificationsScreen = lazy(() => import('./screens/Notifications'));
const TeamScreen = lazy(() => import('./screens/Team'));
const DocumentsScreen = lazy(() => import('./screens/Documents'));
const ActivityScreen = lazy(() => import('./screens/Activity'));
const ProfileScreen = lazy(() => import('./screens/Profile'));

// Construction records kept in the owner's workspace.
const RECORDS: Record<string, React.ComponentType<any>> = {
  business: lazy(() => import('./pages/Dashboard').then(m => ({ default: m.Dashboard }))),
  tasks: lazy(() => import('./pages/Tasks').then(m => ({ default: m.Tasks }))),
  workforce: lazy(() => import('./pages/Workforce').then(m => ({ default: m.Workforce }))),
  materials: lazy(() => import('./pages/Materials').then(m => ({ default: m.Materials }))),
  stakeholders: lazy(() => import('./pages/Stakeholders').then(m => ({ default: m.Stakeholders }))),
  'daily-reports': lazy(() => import('./pages/DailyReports').then(m => ({ default: m.DailyReports }))),
  towers: lazy(() => import('./pages/TowersPage').then(m => ({ default: m.TowersPage }))),
  inventory: lazy(() => import('./pages/UnitInventoryPage').then(m => ({ default: m.UnitInventoryPage }))),
  sales: lazy(() => import('./pages/SalesCustomersPage').then(m => ({ default: m.SalesCustomersPage }))),
  finance: lazy(() => import('./pages/Finance').then(m => ({ default: m.Finance }))),
  statement: lazy(() => import('./pages/ReportsExport').then(m => ({ default: m.ReportsExport }))),
  'project-settings': lazy(() => import('./pages/ProjectSettingsPage').then(m => ({ default: m.ProjectSettingsPage }))),
  company: lazy(() => import('./pages/CompanyProfileSettingsPage').then(m => ({ default: m.CompanyProfileSettingsPage }))),
};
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

const Title = ({ name }: { name: string }) => {
  useEffect(() => { document.title = `${name.replace(/-/g, ' ').replace(/^./, c => c.toUpperCase())} · SafeSite 360`; }, [name]);
  return null;
};

const Records = ({ name, onNewProject }: { name: string; onNewProject: () => void }) => {
  const { workspaceStatus, workspaceSyncError, retryWorkspaceSync } = useBuilderData();
  const { project, projects, ready, selectProject } = useSafety();
  const Screen = RECORDS[name];
  if (!ready || workspaceStatus === 'WORKSPACE_LOADING') return <Page title="Loading"><Loading label="Loading your records" /></Page>;
  if (workspaceStatus === 'WORKSPACE_ERROR') return <Page title="Records unavailable"><Notice tone="error" onRetry={retryWorkspaceSync}>{workspaceSyncError || 'Your records could not be loaded.'}</Notice></Page>;
  const owned = projects.filter(p => p.role === 'owner');
  if (name !== 'company') {
    if (!owned.length) return <Page title="Construction records"><div className="panel"><Empty title="These records belong to the project owner" action={<LinkButton kind="primary" href="#/projects/new">Register a project</LinkButton>}>Register your own project to keep tasks, materials, sales and finance here.</Empty></div></Page>;
    if (project?.role !== 'owner') return <Page title="Choose a project" lead="Construction records are kept per project."><div className="flex flex-wrap gap-2">{owned.map(p => <Button key={p.id} onClick={() => selectProject(p.id)}>{p.name}</Button>)}</div></Page>;
  }
  return <div className="records"><Title name={name} /><Screen onNavigate={(to: string) => navigate(({ dashboard: 'business', safety: 'violations', audit: 'activity', reports: 'statement', 'company-settings': 'company' } as Record<string, string>)[to] || to)} onOpenCreateProject={onNewProject} /></div>;
};

const Screens = () => {
  const { path, key } = useRoute();
  const [a = 'dashboard', b, c] = path;
  const view = () => {
    switch (a) {
      case 'dashboard': return <DashboardScreen />;
      case 'projects': return b === 'new' ? <RegisterScreen /> : b ? <ProjectScreen id={Number(b)} tab={c} /> : <ProjectsScreen />;
      case 'cameras': return b ? <MonitorScreen id={Number(b)} /> : <CamerasScreen />;
      case 'media': return <MediaScreen id={b} />;
      case 'violations': return b ? <ViolationScreen id={Number(b)} /> : <ViolationsScreen />;
      case 'inspections': return <InspectionsScreen id={b ? Number(b) : undefined} />;
      case 'reports': return <ReportsScreen />;
      case 'notifications': return <NotificationsScreen />;
      case 'team': return <TeamScreen />;
      case 'documents': return <DocumentsScreen />;
      case 'activity': return <ActivityScreen />;
      case 'profile': return <ProfileScreen />;
      case 'login': case 'signup': case 'forgot': return <DashboardScreen />;
      default: return RECORDS[a] ? <Records name={a} onNewProject={() => navigate('projects/new')} />
        : <Page title="Page not found"><p className="text-soft">This address does not exist.</p><div className="mt-4"><LinkButton kind="primary" href="#/dashboard">Go to the dashboard</LinkButton></div></Page>;
    }
  };
  return <Boundary resetKey={key}><Suspense fallback={<Page title="Loading"><Loading /></Page>}>{view()}</Suspense></Boundary>;
};

const Main = () => {
  const { currentUser, workspaceSyncError, retryWorkspaceSync } = useBuilderData();
  const [search, setSearch] = useState(false);
  const link = useRoute().path[0] === 'link';

  // One request wakes a sleeping backend while the user is still reading or typing.
  useEffect(() => {
    warmUpBackend();
    let hiddenAt = 0;
    const onVisibility = () => {
      if (document.visibilityState === 'hidden') hiddenAt = Date.now();
      else if (hiddenAt && Date.now() - hiddenAt > RE_WARM_AFTER_HIDDEN_MS) warmUpBackend();
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => document.removeEventListener('visibilitychange', onVisibility);
  }, []);
  const uid = currentUser?.id;
  useEffect(() => { if (!uid) clearCache(); }, [uid]);

  if (link) return <><ConnectionStatusBanner /><Suspense fallback={<div className="p-6"><Loading /></div>}><LinkScreen /></Suspense></>;
  if (!currentUser) return <><ConnectionStatusBanner /><Suspense fallback={<div className="p-6"><Loading /></div>}><AuthScreen /></Suspense></>;
  return (
    <SafetyProvider key={currentUser.id}>
      <Shell onSearch={() => setSearch(true)} banner={<ConnectionStatusBanner syncError={workspaceSyncError} onRetry={retryWorkspaceSync} />}><Screens /></Shell>
      {search && <Suspense fallback={null}><div className="records"><GlobalSearchModal isOpen onClose={() => setSearch(false)} onNavigate={(to: string) => { setSearch(false); navigate(({ dashboard: 'business', cameras: 'cameras', safety: 'violations' } as Record<string, string>)[to] || to); }} /></div></Suspense>}
    </SafetyProvider>
  );
};

export default function App() {
  return <BuilderDataProvider><Main /></BuilderDataProvider>;
}
