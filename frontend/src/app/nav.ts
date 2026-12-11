import { Banknote, Boxes, BriefcaseBusiness, Building2, CalendarDays, Camera, ClipboardCheck, ClipboardList, FileBarChart, FileText, FileVideo, FolderKanban, Handshake, History, LayoutDashboard, ListTodo, NotebookPen, Settings, ShieldAlert, UserCog, Users } from 'lucide-react';
import { useOrg } from './OrgContext';
import { useSafety } from './SafetyContext';

export interface NavItem { to: string; label: string; icon: React.ElementType; words?: string }
export interface NavGroup { title?: string; items: NavItem[] }

/** What this person can open, from their permissions and the modules the organisation uses. The server checks again. */
export const useNav = (): NavGroup[] => {
  const { org, canAny, can, module } = useOrg();
  const { projects, withCap } = useSafety();
  const any = projects.length > 0;
  const has = (p: string) => withCap(p).length > 0 || canAny(p);
  const group = (title: string | undefined, ...items: (NavItem | false | undefined)[]): NavGroup => ({ title, items: items.filter(Boolean) as NavItem[] });
  const client = org?.role === 'customer';
  const safety = module('safety') && any;
  return [
    group(undefined,
      { to: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, words: 'home overview' },
      { to: 'calendar', label: 'Calendar', icon: CalendarDays, words: 'schedule timeline deadlines' }),
    group('Build',
      { to: 'projects', label: client ? 'My projects' : 'Projects', icon: FolderKanban },
      module('tasks') && canAny('tasks.view', 'tasks.own') && { to: 'tasks', label: canAny('tasks.view') ? 'Tasks' : 'My tasks', icon: ListTodo, words: 'milestones board plan' },
      canAny('site.view', 'site.own') && { to: 'site', label: client ? 'Requests' : 'Site diary', icon: NotebookPen, words: 'daily reports notes instructions issues' },
      module('procurement') && canAny('procurement.view') && { to: 'materials', label: 'Materials', icon: Boxes, words: 'stock inventory procurement purchase orders vendors' },
      module('documents') && (any && canAny('documents.view', 'portal.view')) && { to: 'documents', label: 'Documents', icon: FileText, words: 'drawings permits files' }),
    group('Safety',
      safety && has('violations.view') && { to: 'violations', label: 'Violations', icon: ShieldAlert, words: 'alerts findings ppe' },
      safety && has('cameras.view') && { to: 'cameras', label: 'Cameras', icon: Camera, words: 'cctv webcam live monitoring' },
      safety && has('monitoring.run') && { to: 'media', label: 'Photo and video', icon: FileVideo, words: 'upload analyse' },
      safety && has('violations.view') && { to: 'inspections', label: 'Inspections', icon: ClipboardCheck, words: 'checklist walk' },
      module('audits') && canAny('audits.view') && { to: 'audits', label: 'Audits', icon: ClipboardList, words: 'findings corrective quality' },
      safety && has('reports.view') && { to: 'reports', label: 'Safety reports', icon: FileBarChart, words: 'export statistics' }),
    group('Business',
      module('finance') && canAny('finance.view', 'finance.own', 'portal.view') && { to: 'finance', label: canAny('finance.view') ? 'Finance' : client ? 'My invoices' : 'My payments', icon: Banknote, words: 'invoices expenses payments budgets cash' },
      module('sales') && canAny('sales.view') && { to: 'sales', label: 'Sales', icon: BriefcaseBusiness, words: 'leads pipeline quotations units' },
      module('sales') && canAny('customers.view') && { to: 'customers', label: 'Customers', icon: Handshake, words: 'clients crm' },
      module('contractors') && canAny('contractors.view', 'finance.own') && { to: 'contractors', label: canAny('contractors.view') ? 'Contractors' : 'My contracts', icon: Building2, words: 'subcontractors contracts' },
      module('workforce') && canAny('workforce.view', 'workforce.own') && { to: 'workforce', label: canAny('workforce.view') ? 'Workforce' : 'My attendance', icon: Users, words: 'employees attendance crew labour' }),
    group('Organisation',
      (canAny('users.view') || has('members.manage')) && { to: 'people', label: 'People and roles', icon: UserCog, words: 'users team invite permissions' },
      canAny('audit.view') && { to: 'activity', label: 'Activity log', icon: History, words: 'audit trail history' },
      can('settings.manage') && { to: 'settings', label: 'Settings', icon: Settings, words: 'organisation company preferences currency modules' }),
  ].filter(g => g.items.length);
};
