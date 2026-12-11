import { useOrg } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { money, moneyShort } from '../lib/format';
import { href, useRoute } from '../lib/router';
import { RecordList, useTabs } from '../records/RecordList';
import { Figures, Loading, Page, Section, Tabs } from '../ui/kit';
import { Aging, BudgetBlock, CashFlow, MoneyStrip, useFinance } from './blocks';

const Overview = () => {
  const { data: f } = useFinance(); const { project } = useSafety();
  if (!f) return <Loading />;
  const bridge: [string, number, boolean?][] = [['Budget', f.budget], ['Spent so far', -f.spent], ['Promised in contracts and orders', -f.committed], ['Left after promises', f.budget - f.spent - f.committed, true]];
  return <>
    <MoneyStrip />
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1.9fr)_minmax(310px,1fr)]">
      <div className="min-w-0 space-y-4"><CashFlow /><BudgetBlock by="categories" />{!project && <BudgetBlock by="projects" />}</div>
      <div className="min-w-0 space-y-4">
        <Section title="What is left of the budget"><dl>{bridge.map(([k, v, total]) => <div key={k} className={total ? 'mt-1 flex justify-between border-t border-line-strong pt-2 font-semibold' : 'flex justify-between gap-3 py-1'}><dt className={total ? '' : 'text-soft'}>{k}</dt><dd className={`tabular whitespace-nowrap ${v < 0 && total ? 'text-critical' : ''}`}>{v < 0 ? `− ${money(-v)}` : money(v)}</dd></div>)}</dl></Section>
        <Aging />
        <Figures items={[{ label: 'Expenses to approve', value: moneyShort(f.waiting_approval), href: href('finance/expenses', { state: 'submitted' }) }, { label: 'Cash in less cash out', value: moneyShort(f.net_cash), tone: f.net_cash < 0 ? 'critical' : undefined, href: href('finance/payments') }]} />
        <p className="px-1 text-[13.5px] text-soft">Spent counts approved expenses. Margin compares invoices and costs before tax, whether or not they are paid. SafeSite 360 records payments; it never moves money.</p>
      </div>
    </div></>;
};
export default function FinanceScreen() {
  const { path, query } = useRoute(); const { org, canAny } = useOrg(); const { project } = useSafety();
  const full = canAny('finance.view'); const client = org?.role === 'customer';
  const tabs: [string, string][] = full ? [['overview', 'Overview'], ['invoices', 'Invoices'], ['expenses', 'Expenses'], ['payments', 'Payments'], ['budgets', 'Budgets']] : client ? [['invoices', 'Invoices'], ['payments', 'Payments']] : [['expenses', 'Bills'], ['payments', 'Payments']];
  const { tab, id } = useTabs(path, query, tabs.map(t => t[0]));
  return (
    <Page title={full ? 'Finance' : client ? 'My invoices' : 'My payments'} lead={project?.name ?? (full ? 'All projects and company costs' : undefined)} tabs={<Tabs value={tab} items={tabs.map(([t, label]) => ({ id: t, label, href: href(t === tabs[0][0] ? 'finance' : `finance/${t}`) }))} />}>
      {tab === 'overview' ? <Overview /> : <RecordList key={tab} kind={tab} list={`finance/${tab}`} id={id} />}
    </Page>);
}
