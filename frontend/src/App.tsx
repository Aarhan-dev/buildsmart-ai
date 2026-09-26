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

const MainAppContent: React.FC = () => {
  const { currentUser, company, projects, workspaceLoading, workspaceStatus } = useBuilderData();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [isAssistantOpen, setIsAssistantOpen] = useState(false);
  const [isCreateProjectOpen, setIsCreateProjectOpen] = useState(false);
  const [isWizardOpen, setIsWizardOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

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
    return <AuthLandingPage />;
  }

  // 2. Wait for initial cloud workspace sync if no local cache exists
  if (workspaceStatus === 'WORKSPACE_LOADING' && !company && projects.length === 0) {
    return (
      <div className="min-h-screen bg-slate-950 p-8 flex flex-col justify-center max-w-7xl mx-auto space-y-6">
        <div className="flex items-center gap-3">
          <div className="h-4 w-4 rounded-full border-2 border-amber-500 border-t-transparent animate-spin" />
          <span className="text-xs font-semibold text-slate-400">Restoring workspace session...</span>
        </div>
        <DashboardSkeleton />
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
