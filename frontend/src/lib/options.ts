/** Choices offered at sign-up and in the organisation settings. */
export const ORG_KINDS = ['General contractor', 'Real estate developer', 'Subcontractor', 'Project management', 'Architecture and design', 'Government or public body', 'Independent professional', 'Other'];
export const SPECIALISATIONS = ['Residential', 'Commercial', 'Industrial', 'Infrastructure', 'Renovation and interiors', 'Mixed'];
export const SIZES = ['Just me', '2 to 10', '11 to 50', '51 to 200', '201 to 1000', 'More than 1000'];
export const CURRENCIES: [string, string][] = [['INR', 'Indian rupee (INR)'], ['USD', 'US dollar (USD)'], ['EUR', 'Euro (EUR)'], ['GBP', 'British pound (GBP)'], ['AED', 'UAE dirham (AED)'], ['SAR', 'Saudi riyal (SAR)'], ['SGD', 'Singapore dollar (SGD)'], ['AUD', 'Australian dollar (AUD)'], ['CAD', 'Canadian dollar (CAD)'], ['NPR', 'Nepalese rupee (NPR)'], ['BDT', 'Bangladeshi taka (BDT)'], ['LKR', 'Sri Lankan rupee (LKR)'], ['KES', 'Kenyan shilling (KES)'], ['NGN', 'Nigerian naira (NGN)'], ['ZAR', 'South African rand (ZAR)'], ['JPY', 'Japanese yen (JPY)']];
export const DATE_FORMATS: [string, string][] = [['DD MMM YYYY', '9 Dec 2026'], ['DD/MM/YYYY', '09/12/2026'], ['MM/DD/YYYY', '12/09/2026'], ['YYYY-MM-DD', '2026-12-09']];
export const zones = (): string[] => { try { return (Intl as any).supportedValuesOf('timeZone'); } catch { return ['UTC', 'Asia/Kolkata', 'Asia/Dubai', 'Europe/London', 'America/New_York']; } };
export const myZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
/** A first guess the person can change. */
export const guessCurrency = () => { const z = myZone(); return /Kolkata|Calcutta/.test(z) ? 'INR' : /London/.test(z) ? 'GBP' : /^Europe/.test(z) ? 'EUR' : /Dubai/.test(z) ? 'AED' : /Riyadh/.test(z) ? 'SAR' : /Singapore/.test(z) ? 'SGD' : /^Australia/.test(z) ? 'AUD' : /Toronto|Vancouver/.test(z) ? 'CAD' : /^America/.test(z) ? 'USD' : /Tokyo/.test(z) ? 'JPY' : /Johannesburg/.test(z) ? 'ZAR' : /Nairobi/.test(z) ? 'KES' : /Lagos/.test(z) ? 'NGN' : 'INR'; };
/** What someone's day is about. It decides which figures their dashboard puts first. */
export const FOCUS: { id: string; label: string; note: string }[] = [
  { id: 'business', label: 'Running the company', note: 'Money, projects and approvals' },
  { id: 'project', label: 'Managing projects', note: 'Plan, team, budget and progress' },
  { id: 'site', label: 'Working on site', note: 'Tasks, crews and daily reports' },
  { id: 'safety', label: 'Safety', note: 'Cameras, violations and inspections' },
  { id: 'finance', label: 'Finance', note: 'Invoices, expenses and payments' },
  { id: 'sales', label: 'Sales', note: 'Leads, quotations and customers' },
];
export const MODULES: { id: string; label: string; note: string }[] = [
  { id: 'projects', label: 'Projects', note: 'Always on' }, { id: 'tasks', label: 'Tasks and schedule', note: 'Who does what by when' }, { id: 'safety', label: 'Safety and cameras', note: 'Violations, monitoring, inspections' },
  { id: 'finance', label: 'Finance', note: 'Budgets, invoices, payments' }, { id: 'workforce', label: 'Workforce', note: 'Employees and attendance' }, { id: 'procurement', label: 'Materials', note: 'Stock and purchase orders' },
  { id: 'contractors', label: 'Contractors', note: 'Contracts and delivery record' }, { id: 'sales', label: 'Sales and customers', note: 'Leads, quotations, units' }, { id: 'audits', label: 'Audits', note: 'Findings and follow-up' }, { id: 'documents', label: 'Documents', note: 'Plans, permits, certificates' },
];
