import { 
  Project, Tower, Floor, Unit, Customer, PaymentRecord, Expense, 
  Task, Milestone, Worker, Incident, DocumentItem, DashboardMetrics,
  CashflowPoint, TowerProgressPoint
} from '../types';

export interface DashboardMetricsInput {
  projects: Project[];
  selectedProjectId: string | null;
  towers: Tower[];
  floors: Floor[];
  units: Unit[];
  customers: Customer[];
  payments: PaymentRecord[];
  expenses: Expense[];
  tasks: Task[];
  milestones: Milestone[];
  workers: Worker[];
  incidents: Incident[];
  documents: DocumentItem[];
}

/**
 * Centralized Metrics Layer for BuildSmart AI.
 * Calculates all KPIs, financial reconciliations, cashflows, and progress
 * strictly from authoritative workspace domain state.
 */
export function calculateDashboardMetrics(input: DashboardMetricsInput): DashboardMetrics {
  const {
    projects, selectedProjectId, towers, floors, units, customers,
    payments, expenses, tasks, milestones, workers, incidents, documents
  } = input;

  // 1. Scope entities by selected project (or all if global)
  const scopedProjects = selectedProjectId ? projects.filter(p => p.id === selectedProjectId) : projects;
  const scopedTowers = selectedProjectId ? towers.filter(t => t.project_id === selectedProjectId) : towers;
  const scopedUnits = selectedProjectId ? units.filter(u => u.project_id === selectedProjectId) : units;
  const scopedCustomers = selectedProjectId ? customers.filter(c => c.project_id === selectedProjectId) : customers;
  
  const customerIdSet = new Set(scopedCustomers.map(c => c.id));
  const scopedPayments = selectedProjectId
    ? payments.filter(p => customerIdSet.has(p.customer_id) || scopedUnits.some(u => u.id === p.unit_id))
    : payments;

  const scopedExpenses = selectedProjectId ? expenses.filter(e => e.project_id === selectedProjectId) : expenses;
  const scopedTasks = selectedProjectId ? tasks.filter(t => t.project_id === selectedProjectId) : tasks;
  const scopedWorkers = selectedProjectId ? workers.filter(w => w.project_id === selectedProjectId) : workers;
  const scopedIncidents = selectedProjectId ? incidents.filter(i => i.project_id === selectedProjectId) : incidents;
  const scopedDocuments = selectedProjectId ? documents.filter(d => d.project_id === selectedProjectId) : documents;

  // 2. Inventory Metrics
  const totalUnits = scopedUnits.length;
  const availableUnits = scopedUnits.filter(u => u.status === 'available').length;
  const holdUnits = scopedUnits.filter(u => u.status === 'hold').length;
  const bookedUnits = scopedUnits.filter(u => u.status === 'booked').length;
  const soldUnits = scopedUnits.filter(u => u.status === 'sold').length;

  // 3. Sales & Collections Financials
  const agreementValue = scopedCustomers.reduce((sum, c) => sum + (Number(c.agreement_value) || 0), 0);
  const collectedAmount = scopedPayments.reduce((sum, p) => sum + (Number(p.amount) || 0), 0);
  const outstandingAmount = Math.max(0, agreementValue - collectedAmount);
  const collectionPercentage = agreementValue > 0 ? Math.min(100, Math.round((collectedAmount / agreementValue) * 100)) : 0;

  // 4. Project Budget & Expenses (Civil & Construction Capital)
  const totalBudget = scopedProjects.reduce((sum, p) => sum + (Number(p.budget) || 0), 0);
  const totalSpent = scopedExpenses.reduce((sum, e) => sum + (Number(e.amount) || 0), 0);
  const remainingBudget = Math.max(0, totalBudget - totalSpent);
  const budgetUtilizationPct = totalBudget > 0 ? Math.round((totalSpent / totalBudget) * 100) : 0;

  // 5. Construction Progress
  let overallProgressPct = 0;
  if (scopedTasks.length > 0) {
    const totalTaskProgress = scopedTasks.reduce((sum, t) => sum + (Number(t.progress_pct) || 0), 0);
    overallProgressPct = Math.round(totalTaskProgress / scopedTasks.length);
  } else if (scopedTowers.length > 0) {
    const totalTowerProgress = scopedTowers.reduce((sum, t) => sum + (Number(t.current_progress) || 0), 0);
    overallProgressPct = Math.round(totalTowerProgress / scopedTowers.length);
  }

  // 6. Workforce & Safety
  const activeWorkersCount = scopedWorkers.filter(w => w.is_currently_on_site || w.status === 'active').length;
  const totalWorkersCount = scopedWorkers.length;
  const openIncidentsCount = scopedIncidents.filter(i => i.status !== 'resolved').length;
  const totalIncidentsCount = scopedIncidents.length;

  // 7. Tower Progress Breakdown List
  const towerProgressList: TowerProgressPoint[] = scopedTowers.map(t => {
    const towerUnits = scopedUnits.filter(u => u.tower_id === t.id);
    const towerFloors = floors.filter(f => f.tower_id === t.id);
    const towerTasks = scopedTasks.filter(task => task.tower_id === t.id);

    let progress = t.current_progress || 0;
    if (towerTasks.length > 0) {
      progress = Math.round(towerTasks.reduce((s, tk) => s + (tk.progress_pct || 0), 0) / towerTasks.length);
    } else if (towerFloors.length > 0) {
      progress = Math.round(towerFloors.reduce((s, fl) => s + (fl.construction_progress || 0), 0) / towerFloors.length);
    }

    return {
      id: t.id,
      name: t.name,
      progress: Math.min(100, Math.max(0, progress)),
      units: towerUnits.length || t.units_count || 0,
      floors: towerFloors.length || t.floors_count || 0
    };
  });

  // 8. Real Monthly Cashflow Trend (Grouped by actual transaction dates)
  const monthMap = new Map<string, { agreements: number; collections: number; expenses: number }>();

  // Add months from payments
  scopedPayments.forEach(p => {
    if (!p.date) return;
    const monthKey = p.date.substring(0, 7); // e.g. "2026-04"
    if (!monthMap.has(monthKey)) {
      monthMap.set(monthKey, { agreements: 0, collections: 0, expenses: 0 });
    }
    monthMap.get(monthKey)!.collections += Number(p.amount) || 0;
  });

  // Add months from expenses
  scopedExpenses.forEach(e => {
    if (!e.date) return;
    const monthKey = e.date.substring(0, 7);
    if (!monthMap.has(monthKey)) {
      monthMap.set(monthKey, { agreements: 0, collections: 0, expenses: 0 });
    }
    monthMap.get(monthKey)!.expenses += Number(e.amount) || 0;
  });

  // Add months from booking agreements
  scopedCustomers.forEach(c => {
    if (!c.booking_date) return;
    const monthKey = c.booking_date.substring(0, 7);
    if (!monthMap.has(monthKey)) {
      monthMap.set(monthKey, { agreements: 0, collections: 0, expenses: 0 });
    }
    monthMap.get(monthKey)!.agreements += Number(c.agreement_value) || 0;
  });

  const sortedMonths = Array.from(monthMap.keys()).sort();
  let runningAgreements = 0;
  let runningCollections = 0;
  let runningExpenses = 0;

  const cashflowTrend: CashflowPoint[] = sortedMonths.map(mKey => {
    const data = monthMap.get(mKey)!;
    runningAgreements += data.agreements;
    runningCollections += data.collections;
    runningExpenses += data.expenses;

    const dateObj = new Date(mKey + '-01');
    const monthLabel = !isNaN(dateObj.getTime())
      ? dateObj.toLocaleDateString('en-US', { month: 'short', year: '2-digit' })
      : mKey;

    return {
      month: monthLabel,
      agreements: runningAgreements,
      collections: runningCollections,
      expenses: runningExpenses
    };
  });

  return {
    totalProjects: projects.length,
    activeProjects: scopedProjects.filter(p => p.status === 'in_progress' || (p.status as string) === 'active' || !p.status).length,
    totalTowers: scopedTowers.length,
    totalUnits,
    availableUnits,
    holdUnits,
    bookedUnits,
    soldUnits,
    agreementValue,
    collectedAmount,
    outstandingAmount,
    collectionPercentage,
    totalBudget,
    totalSpent,
    remainingBudget,
    budgetUtilizationPct,
    activeWorkersCount,
    totalWorkersCount,
    openIncidentsCount,
    totalIncidentsCount,
    overallProgressPct,
    totalDocumentsCount: scopedDocuments.length,
    cashflowTrend,
    towerProgressList
  };
}
