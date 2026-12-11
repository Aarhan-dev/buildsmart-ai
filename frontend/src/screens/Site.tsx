import { useOrg } from '../app/OrgContext';
import { useSafety } from '../app/SafetyContext';
import { href, useRoute } from '../lib/router';
import { RecordList, useTabs } from '../records/RecordList';
import { Page, Tabs } from '../ui/kit';

export default function SiteScreen() {
  const { path, query } = useRoute(); const { org, canAny } = useOrg(); const { project } = useSafety();
  const staff = canAny('site.view'); const client = org?.role === 'customer'; const write = canAny('site.create');
  const { tab, id } = useTabs(path, query, staff ? ['reports', 'notes'] : ['notes']);
  return (
    <Page title={client ? 'Requests' : staff ? 'Site diary' : 'Instructions and requests'} lead={client ? 'Questions and requests to the project team.' : project?.name ?? 'All your projects'}
      tabs={staff && <Tabs value={tab} items={[{ id: 'reports', label: 'Daily reports', href: href('site') }, { id: 'notes', label: 'Notes, issues and instructions', href: href('site/notes') }]} />}>
      {tab === 'reports' ? <RecordList kind="site-reports" list="site/reports" id={id} /> : <RecordList kind="site-notes" list="site/notes" id={id} start={write ? undefined : { kind: 'request', severity: 'low' }} lock={write ? undefined : ['kind', 'severity', 'assigned_to']} addLabel={write ? undefined : 'New request'} />}
    </Page>);
}
