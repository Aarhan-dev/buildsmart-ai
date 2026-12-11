import { useEffect } from 'react';
import { useOrg, useOrgUrl } from '../app/OrgContext';
import { useApi } from '../lib/data';
import { day, money, qty } from '../lib/format';
import { useLightPaper } from '../lib/theme';
import { href } from '../lib/router';
import type { Row } from '../records/kinds';
import { Button, LinkButton, Loading, Notice } from '../ui/kit';

const SPEC: Record<string, { name: (r: Row) => string; back: string; to: string; party: string }> = {
  invoices: { name: () => 'Invoice', back: 'finance/invoices', to: 'customer', party: 'Billed to' }, quotes: { name: r => r.kind === 'estimate' ? 'Estimate' : r.kind === 'proposal' ? 'Proposal' : 'Quotation', back: 'sales/quotes', to: 'customer', party: 'Prepared for' }, orders: { name: () => 'Purchase order', back: 'materials/orders', to: 'vendor', party: 'Vendor' },
};
/** A sheet of paper: the document as the customer or vendor gets it. The browser saves it as PDF. */
export default function PrintScreen({ kind, id }: { kind: string; id: number }) {
  const url = useOrgUrl(); const { org, canAny } = useOrg(); const s = SPEC[kind];
  const { data: r, error, reload } = useApi<Row>(s ? url(`records/${kind}/${id}`) : null);
  useLightPaper();
  const pid = r?.[`${s?.to}_id`];
  const { data: party } = useApi<Row>(s && pid && canAny(s.to === 'customer' ? 'customers.view' : 'procurement.view') ? url(`records/${s.to}s/${pid}`) : null);
  useEffect(() => { if (r) document.title = `${s.name(r)} ${r.number}`; }, [r, s]);
  if (!s) return <div className="p-8"><Notice tone="error">This document does not exist.</Notice></div>;
  if (!r || !org) return <div className="mx-auto max-w-[820px] p-8">{error ? <Notice tone="error" onRetry={reload}>{error}</Notice> : <Loading />}</div>;
  const dates: [string, string][] = kind === 'invoices' ? [['Invoice date', day(r.issued_on)], ['Due date', day(r.due_on)]] : kind === 'quotes' ? [['Date', day(r.issued_on ?? r.created_at)], ['Valid until', day(r.valid_until, '')]] : [['Date', day(r.ordered_at ?? r.created_at)], ['Expected on', day(r.expected_on, '')]];
  const status = kind === 'invoices' ? { draft: 'Draft, not issued', void: 'Void', paid: 'Paid' }[r.state as string] : r.status === 'draft' ? 'Draft' : r.status === 'cancelled' ? 'Cancelled' : undefined;
  return (
    <div className="min-h-dvh bg-low-tint py-6 print:bg-white print:py-0">
      <div className="no-print mx-auto mb-4 flex max-w-[820px] justify-between px-4"><LinkButton href={href(`${s.back}/${id}`)}>Back</LinkButton><Button kind="primary" onClick={() => window.print()}>Print or save as PDF</Button></div>
      <article className="print-area mx-auto max-w-[820px] bg-white px-7 py-9 shadow-pop sm:px-12 sm:py-12 print:px-0 print:py-0">
        <header className="flex flex-wrap items-start justify-between gap-6 border-b-2 border-ink pb-6"><div><p className="font-head text-[24px] font-semibold leading-tight">{org.name}</p><p className="mt-1 text-soft">{[org.location, org.country].filter(Boolean).join(', ')}</p><p className="text-soft">{[org.contact_phone, org.contact_email].filter(Boolean).join(', ')}</p>{org.tax_id && <p className="text-soft">Tax number {org.tax_id}</p>}</div><div className="text-right"><h1 className="text-[30px] leading-none">{s.name(r)}</h1><p className="figure mt-1.5 text-[19px]">{r.number}</p>{status && <p className="mt-1 font-semibold uppercase text-critical">{status}</p>}</div></header>
        <section className="grid gap-6 py-6 sm:grid-cols-2"><div><h2 className="text-[14px] font-medium text-soft">{s.party}</h2><p className="font-semibold">{party?.company || party?.name || r[`${s.to}_name`] || r.lead_name}</p>{party && <p className="whitespace-pre-line text-soft">{[party.company && party.name, party.address, party.phone, party.email, party.tax_id && `Tax number ${party.tax_id}`].filter(Boolean).join('\n')}</p>}</div>
          <dl className="grid grid-cols-[auto_1fr] content-start gap-x-6 gap-y-1 sm:justify-self-end">{[...dates, ['Project', r.project_name], ...(kind === 'quotes' ? [['Subject', r.title]] : [])].filter(x => x[1]).map(([a, b]) => <div key={a} className="contents"><dt className="text-soft">{a}</dt><dd className="text-right">{b}</dd></div>)}</dl></section>
        <table className="w-full border-collapse text-[14.5px]"><thead><tr className="border-y border-ink text-left">{['Description', 'Quantity', 'Rate', 'Amount'].map((h, i) => <th key={h} className={`py-2 font-semibold ${i ? 'text-right' : ''}`}>{h}</th>)}</tr></thead><tbody>{r.lines.map((l: any, i: number) => <tr key={i} className="border-b border-line"><td className="py-2.5 pr-4">{l.material_name ?? l.description}</td><td className="tabular whitespace-nowrap py-2.5 text-right">{qty(l.quantity)} {l.unit}</td><td className="tabular whitespace-nowrap py-2.5 pl-4 text-right">{money(l.rate)}</td><td className="tabular whitespace-nowrap py-2.5 pl-4 text-right">{money(l.amount ?? l.quantity * l.rate)}</td></tr>)}</tbody></table>
        <dl className="ml-auto mt-4 grid max-w-[300px] grid-cols-2 gap-y-1 text-right"><dt className="text-soft">Subtotal</dt><dd className="tabular">{money(r.subtotal)}</dd><dt className="text-soft">Tax {r.tax_rate}%</dt><dd className="tabular">{money(r.tax)}</dd><dt className="border-t border-ink pt-1.5 font-semibold">Total</dt><dd className="figure border-t border-ink pt-1 text-[21px]">{money(r.total)}</dd>{kind === 'invoices' && r.paid > 0 && <><dt className="text-soft">Received</dt><dd className="tabular">{money(r.paid)}</dd><dt className="font-semibold">Still due</dt><dd className="tabular font-semibold">{money(r.balance)}</dd></>}</dl>
        {(r.notes || r.terms) && <section className="mt-9 border-t border-line pt-4"><h2 className="text-[15px]">{r.terms ? 'Terms' : 'Notes'}</h2><p className="mt-1 whitespace-pre-line text-soft">{r.terms || r.notes}</p></section>}
      </article></div>);
}
