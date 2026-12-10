import { useState } from 'react';
import { invalidate, send, useApi } from '../lib/data';
import { ago } from '../lib/format';
import { href, navigate } from '../lib/router';
import type { Notice as Item } from '../lib/types';
import { Button, cx, Empty, Loading, Notice, Page, Pager, SeverityTag } from '../ui/kit';

const target = (n: Item) => n.violation_id ? `violations/${n.violation_id}` : n.kind === 'invite' ? 'projects' : n.kind === 'analysis' ? 'media' : n.kind === 'inspection' ? 'inspections' : n.kind === 'team' ? 'team' : 'dashboard';

export default function NotificationsScreen() {
  const [skip, setSkip] = useState(0); const [unread, setUnread] = useState(false);
  const { data, error, reload } = useApi<{ unread: number; items: Item[] }>(`/notifications?limit=30&skip=${skip}${unread ? '&unread=true' : ''}`);
  const read = (ids: number[] | null) => send('post', '/notifications/read', { ids }).then(() => invalidate('/notifications')).catch(() => undefined);
  return (
    <Page title="Notifications" actions={<><Button aria-pressed={unread} onClick={() => { setUnread(v => !v); setSkip(0); }}>{unread ? 'Show all' : 'Unread only'}</Button><Button disabled={!data?.unread} onClick={() => read(null)}>Mark all as read</Button></>}>
      {error && <Notice tone="error" onRetry={reload}>{error}</Notice>}
      {!data ? !error && <Loading /> : <div className="panel">{data.items.length ? <ul>{data.items.map(n => <li key={n.id} className="border-t border-line first:border-t-0"><a href={href(target(n))} onClick={e => { e.preventDefault(); if (!n.read) void read([n.id]); navigate(target(n)); }} className={cx('flex items-start gap-3 px-4 py-3 hover:bg-sunken sm:px-5', !n.read && 'bg-tint/50')}><span aria-hidden="true" className={cx('mt-2 h-2 w-2 shrink-0 rounded-full', n.read ? 'bg-transparent' : 'bg-accent')} /><span className="min-w-0 flex-1"><span className={n.read ? '' : 'font-semibold'}>{n.title}{!n.read && <span className="sr-only"> (unread)</span>}</span>{n.body && <span className="block truncate text-soft">{n.body}</span>}<span className="block text-[13.5px] text-soft">{ago(n.created_at)}</span></span>{n.severity && <SeverityTag value={n.severity} />}</a></li>)}</ul> : <Empty title={unread ? 'Nothing unread' : 'No notifications yet'}>You are told here about new findings to review, work assigned to you, and due dates that pass.</Empty>}
        {(skip > 0 || data.items.length === 30) && <Pager skip={skip} limit={30} total={skip + data.items.length + (data.items.length === 30 ? 1 : 0)} onChange={setSkip} />}</div>}
    </Page>);
}
