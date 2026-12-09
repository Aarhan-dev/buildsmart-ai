import React, { useState, useEffect } from 'react';
import { BuilderDataProvider, useBuilderData } from './context/BuilderDataContext';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { GlobalSearchModal } from './components/common/GlobalSearchModal';
import { AIAssistantDrawer } from './components/ai/AIAssistantDrawer';
import { CompanySetupModal } from './components/onboarding/CompanySetupModal';
import { CreateFirstProjectModal } from './components/onboarding/CreateFirstProjectModal';
import { ProjectWizardModal } from './components/onboarding/ProjectWizardModal';

// Pages
import { AuthLandingPage } from './pages/AuthLandingPage';
import { Dashboard } from './pages/Dashboard';
import { ProjectsPage } from './pages/Projects';
import { ProjectSettingsPage } from './pages/ProjectSettingsPage';
import { TowersPage } from './pages/TowersPage';
import { UnitInventoryPage } from './pages/UnitInventoryPage';
import { SalesCustomersPage } from './pages/SalesCustomersPage';
import { Tasks } from './pages/Tasks';
import { Materials } from './pages/Materials';
import { Workforce } from './pages/Workforce';
import { Stakeholders } from './pages/Stakeholders';
import { Finance } from './pages/Finance';
import { Documents } from './pages/Documents';
import { DailyReports } from './pages/DailyReports';
import { CameraHub } from './pages/CameraHub';
import { SafetyDashboard } from './pages/SafetyDashboard';
import { AIInsightsPage } from './pages/AIInsightsPage';
import { ReportsExport } from './pages/ReportsExport';
import { TeamManagementPage } from './pages/TeamManagementPage';
import { CompanyProfileSettingsPage } from './pages/CompanyProfileSettingsPage';
import { AuditPage } from './pages/AuditPage';
import { DashboardSkeleton } from './components/common/Skeleton';
import { ConnectionStatusBanner } from './components/common/ConnectionStatusBanner';
import { warmUpBackend } from './services/api';
import { AlertCircle, RefreshCw } from 'lucide-react';

// Re-warm the backend only after the tab has been hidden long enough for Render to sleep.
const RE_WARM_AFTER_HIDDEN_MS = 10 * 60 * 1000;

const MainAppContent: React.FC = () => {
  const { currentUser, company, projects, workspaceStatus, workspaceSyncError, retryWorkspaceSync, logout } = useBuilderData();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isAssistantOpen, setIsAssistantOpen] = useState(false);
  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);
  const [isWizardOpen, setIsWizardOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  // Start waking the backend immediately (one request) so it is ready by the time the user
  // signs in or the workspace loads; repeat once when returning to a long-hidden tab.
  useEffect(() => {
    warmUpBackend();
    let hiddenAt = 0;
    const onVisibility = () => {
      if (document.visibilityState === 'hidden') {
        hiddenAt = Date.now();
      } else if (hiddenAt && Date.now() - hiddenAt > RE_WARM_AFTER_HIDDEN_MS) {
        warmUpBackend();
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => document.removeEventListener('visibilitychange', onVisibility);
  }, []);

  // Keyboard shortcut for Cmd+K
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setIsSearchOpen(prev => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // 1. If not authenticated, show landing / auth page
  if (!currentUser) {
    return (
      <>
        <ConnectionStatusBanner />
        <AuthLandingPage />
      </>
    );
  }

  // 2a. Cloud workspace could not be loaded and nothing is cached: explain and offer a retry
  // (previously this fell through to company onboarding, as if the account were empty).
  if (workspaceStatus === 'WORKSPACE_ERROR' && !company && projects.length === 0) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center p-6">
        <div role="alert" className="max-w-md w-full rounded-3xl border border-slate-800 bg-slate-900/90 p-8 space-y-4 text-center">
          <AlertCircle className="h-8 w-8 text-rose-400 mx-auto" aria-hidden="true" />
          <h1 className="text-lg font-bold text-white">We couldn't load your workspace</h1>
          <p className="text-xs text-slate-400">{workspaceSyncError || 'The server could not be reached.'}</p>
          <div className="flex items-center justify-center gap-3 pt-2">
            <button
              type="button"
              onClick={retryWorkspaceSync}
              className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 text-xs font-bold hover:brightness-110 inline-flex items-center gap-1.5"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" /> Try again
            </button>
            <button
              type="button"
              onClick={logout}
              className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold hover:bg-slate-700"
            >
              Sign out
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 2. Wait for initial cloud workspace sync if no local cache exists
  if (workspaceStatus === 'WORKSPACE_LOADING' && !company && projects.length === 0) {
    return (
      <div className="min-h-screen bg-slate-950">
        <ConnectionStatusBanner />
        <div className="p-4 sm:p-8 flex flex-col justify-center max-w-7xl mx-auto space-y-6">
        <div className="flex items-center gap-3" role="status" aria-live="polite">
          <div className="h-4 w-4 rounded-full border-2 border-amber-500 border-t-transparent animate-spin" aria-hidden="true" />
          <span className="text-xs font-semibold text-slate-400">Restoring workspace session...</span>
        </div>
        <DashboardSkeleton />
        </div>
      </div>
    );
  }

  // 3. If authenticated but company profile not created yet, show onboarding
  if (!company) {
    return (
      <CompanySetupModal
        isOpen={true}
        onComplete={() => {}}
      />
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans antialiased">
      <ConnectionStatusBanner syncError={workspaceSyncError} onRetry={retryWorkspaceSync} />
      {/* Top Navigation */}
      <Navbar
        onOpenSearch={() => setIsSearchOpen(true)}
        onOpenAssistant={() => setIsAssistantOpen(true)}
        onOpenCreateProject={() => setIsCreateProjectOpen(true)}
        onOpenWizard={() => setIsWizardOpen(true)}
        onNavigate={setActiveTab}
        onToggleMobileMenu={() => setIsMobileMenuOpen(prev => !prev)}
        isMobileMenuOpen={isMobileMenuOpen}
      />

      {/* Main Workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Sidebar */}
        <Sidebar
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          isOpenMobile={isMobileMenuOpen}
          onCloseMobile={() => setIsMobileMenuOpen(false)}
        />

        {/* Content View */}
        <main className="flex-1 overflow-y-auto bg-slate-950">
          {activeTab === 'dashboard' && (
            <Dashboard
              onNavigate={setActiveTab}
              onOpenCreateProject={() => setIsCreateProjectOpen(true)}
              onOpenAssistant={() => setIsAssistantOpen(true)}
            />
          )}
          {activeTab === 'projects' && (
            <ProjectsPage
              onOpenCreateModal={() => setIsCreateProjectOpen(true)}
              onOpenWizard={() => setIsWizardOpen(true)}
              onSelectProject={setActiveTab}
            />
          )}
          {activeTab === 'project-settings' && <ProjectSettingsPage />}
          {activeTab === 'towers' && <TowersPage />}
          {activeTab === 'inventory' && <UnitInventoryPage />}
          {activeTab === 'sales' && <SalesCustomersPage />}
          {activeTab === 'tasks' && <Tasks />}
          {activeTab === 'materials' && <Materials />}
          {activeTab === 'workforce' && <Workforce />}
          {activeTab === 'stakeholders' && <Stakeholders />}
          {activeTab === 'finance' && <Finance />}
          {activeTab === 'documents' && <Documents />}
          {activeTab === 'daily-reports' && <DailyReports />}
          {activeTab === 'cameras' && <CameraHub />}
          {activeTab === 'safety' && <SafetyDashboard />}
          {activeTab === 'ai-insights' && <AIInsightsPage />}
          {activeTab === 'audit' && <AuditPage />}
          {activeTab === 'reports' && <ReportsExport />}
          {activeTab === 'team' && <TeamManagementPage />}
          {activeTab === 'company-settings' && <CompanyProfileSettingsPage />}
        </main>
      </div>

      {/* Global Search Modal */}
      <GlobalSearchModal
        isOpen={isSearchOpen}
        onClose={() => setIsSearchOpen(false)}
        onNavigate={setActiveTab}
      />

      {/* AI Assistant Drawer */}
      <AIAssistantDrawer
        isOpen={isAssistantOpen}
        onClose={() => setIsAssistantOpen(false)}
      />

      {/* Create Project Modal */}
      <CreateFirstProjectModal
        isOpen={isCreateProjectOpen}
        onClose={() => setIsCreateProjectOpen(false)}
        onProjectCreated={() => {
          setIsCreateProjectOpen(false);
          setIsWizardOpen(true);
        }}
      />

      {/* 9-Step Project Wizard Modal */}
      <ProjectWizardModal
        isOpen={isWizardOpen}
        onClose={() => setIsWizardOpen(false)}
      />
    </div>
  );
};

export function App() {
  return (
    <BuilderDataProvider>
      <MainAppContent />
    </BuilderDataProvider>
  );
}

export default App;
