import { useSafety } from '../app/SafetyContext';
import { href, useRoute } from '../lib/router';
import { RecordList, useTabs } from '../records/RecordList';
import { Page, Tabs } from '../ui/kit';

export default function AuditsScreen() {
  const { path, query } = useRoute(); const { project } = useSafety(); const { tab, id } = useTabs(path, query, ['list', 'findings']);
  return <Page title="Audits" lead={project?.name ?? 'Quality, safety, financial and contractor audits'} tabs={<Tabs value={tab} items={[{ id: 'list', label: 'Audits', href: href('audits') }, { id: 'findings', label: 'Findings', href: href('audits/findings') }]} />}>
    {tab === 'list' ? <RecordList kind="audits" list="audits" id={id} /> : <RecordList kind="findings" list="audits/findings" id={id} canAdd={false} />}</Page>;
}
