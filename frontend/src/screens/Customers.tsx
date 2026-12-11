import { useRoute } from '../lib/router';
import { RecordList, useTabs } from '../records/RecordList';
import { Page } from '../ui/kit';

export default function CustomersScreen() {
  const { path, query } = useRoute(); const { id } = useTabs(path, query, ['list']);
  return <Page title="Customers" lead="Clients with their quotations, invoices and units"><RecordList kind="customers" list="customers" id={id} /></Page>;
}
