import { useOrg } from '../app/OrgContext';
import { href, useRoute } from '../lib/router';
import { RecordList, useTabs } from '../records/RecordList';
import { Page, Tabs } from '../ui/kit';

export default function ContractorsScreen() {
  const { path, query } = useRoute(); const { canAny } = useOrg(); const full = canAny('contractors.view');
  const { tab, id } = useTabs(path, query, full ? ['list', 'contracts'] : ['contracts']);
  return <Page title={full ? 'Contractors' : 'My contracts'} lead={full ? 'Who works for you, on which terms, and how reliably' : undefined} tabs={full && <Tabs value={tab} items={[{ id: 'list', label: 'Contractors', href: href('contractors') }, { id: 'contracts', label: 'Contracts', href: href('contractors/contracts') }]} />}>
    {tab === 'list' ? <RecordList kind="contractors" list="contractors" id={id} /> : <RecordList kind="contracts" list="contractors/contracts" id={id} />}</Page>;
}
