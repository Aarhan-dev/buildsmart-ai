import { Plus } from 'lucide-react';
import { navigate } from '../lib/router';
import { Menu, menuItem } from '../ui/kit';
import { useOrg } from './OrgContext';
import { useSafety } from './SafetyContext';

/** Things a person adds often, limited to what their role may add. Each opens the form on its own page. */
export const useCreate = () => {
  const { can, canAny, module } = useOrg();
  const { projects, withCap } = useSafety();
  const any = projects.length > 0;
  return ([
    [module('tasks') && any && canAny('tasks.create'), 'Task', 'tasks', { new: 'tasks' }],
    [any && canAny('site.create'), 'Daily report', 'site', { new: 'site-reports' }],
    [any && canAny('site.create'), 'Site note', 'site', { tab: 'notes', new: 'site-notes' }],
    [module('safety') && withCap('violations.report').length > 0, 'Safety violation', 'violations', { report: 1 }],
    [module('procurement') && any && canAny('procurement.request'), 'Material request', 'materials', { tab: 'requests', new: 'material-requests' }],
    [module('finance') && canAny('finance.create'), 'Expense', 'finance', { tab: 'expenses', new: 'expenses' }],
    [module('finance') && any && canAny('finance.create'), 'Invoice', 'finance', { tab: 'invoices', new: 'invoices' }],
    [module('sales') && canAny('sales.create'), 'Lead', 'sales', { new: 'leads' }],
    [module('sales') && canAny('customers.create'), 'Customer', 'customers', { new: 'customers' }],
    [can('project.create'), 'Project', 'projects/new', undefined],
  ] as [boolean, string, string, Record<string, string | number> | undefined][]).filter(x => x[0]).map(([, label, to, query]) => ({ label, to, query }));
};

export const CreateMenu = () => {
  const items = useCreate();
  if (!items.length) return null;
  return (
    <Menu label="Add something" width="w-52" className="btn btn-primary btn-sm !px-2.5 sm:!px-3" trigger={<><Plus size={17} aria-hidden="true" /><span className="hidden sm:inline">New</span></>}>
      {close => items.map(i => <button key={i.label} type="button" onClick={() => { close(); navigate(i.to, i.query); }} className={menuItem}>{i.label}</button>)}
    </Menu>);
};
