import { useState } from 'react';
import { Bell } from 'lucide-react';
import { useOrg } from '../app/OrgContext';
import { openNotice } from '../app/Shell';
import { explain, invalidate, send, useApi } from '../lib/data';
import { ago } from '../lib/format';
import type { Notice as Item } from '../lib/types';
import { Button, cx, Empty, Loading, Notice, Page, Pager, SeverityTag, Tabs, toast } from '../ui/kit';

export default function NotificationsScreen() {
  const { org, orgs, switchTo } = useOrg(); const [skip, setSkip] = useState(0); const [show, setShow] = useState('all');
  const { data, error, reload } = useApi<{ unread: number; items: Item[] }>(`/notifications?limit=30&skip=${skip}${show === 'unread' ? '&unread=true' : ''}`);
  const all = () => send('post', '/notifications/read', { ids: null }).then(() => invalidate('/notifications')).catch(e => toast(explain(e), 'error'));
  const other = (n: Item) => n.org_id && n.org_id !== org?.id ? orgs.find(o => o.id === n.org_id)?.name : '';
  return (
    <Page wide={false} title="Notifications" actions={<Button disabled={!data?.unread} onClick={all}>Mark all as read</Button>} tabs={<Tabs value={show} onChange={v => { setShow(v); setSkip(0); }} items={[{ id: 'all', label: 'All' }, { id: 'unread', label: 'Unread', count: data?.unread }]} />}>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {!data ? !error && <Loading /> : <div className="panel overflow-hidden">{data.items.length ? <ul>{data.items.map(n => <li key={n.id} className="border-t border-line first:border-t-0"><button type="button" onClick={() => openNotice(n, org?.id, switchTo)} className={cx('flex w-full items-start gap-3 px-4 py-3 text-left hover:bg-[#f7f9ff] sm:px-5', !n.read && 'bg-tint/50')}><span aria-hidden="true" className={cx('mt-2 h-2 w-2 shrink-0 rounded-full', n.read ? 'bg-transparent' : 'bg-accent')} /><span className="min-w-0 flex-1"><span className={n.read ? '' : 'font-semibold'}>{n.title}{!n.read && <span className="sr-only"> (unread)</span>}</span>{n.body && <span className="block truncate text-soft">{n.body}</span>}<span className="block text-[13.5px] text-soft">{[ago(n.created_at), other(n)].filter(Boolean).join(', ')}</span></span>{n.severity && <SeverityTag value={n.severity} />}</button></li>)}</ul> : <Empty icon={Bell} title={show === 'unread' ? 'Nothing unread' : 'No notifications yet'}>Work assigned to you, approvals, safety findings and passed due dates show up here.</Empty>}
        {(skip > 0 || data.items.length === 30) && <Pager skip={skip} limit={30} total={skip + data.items.length + (data.items.length === 30 ? 1 : 0)} onChange={setSkip} />}</div>}
    </Page>);
}
