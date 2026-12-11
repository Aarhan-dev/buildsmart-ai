import React from 'react';
import { useSafety } from '../../app/SafetyContext';
import { href } from '../../lib/router';
import { Page, Tabs } from '../../ui/kit';

export type MonitoringTab = 'live' | 'photos' | 'videos';
/** The shared head of everything under Safety Monitoring. */
export const MonitoringPage: React.FC<{ tab: MonitoringTab; title?: string; lead?: React.ReactNode; actions?: React.ReactNode; back?: { href: string; label: string }; children: React.ReactNode }> = ({ tab, title = 'Safety Monitoring', ...rest }) => {
  const { withCap } = useSafety();
  if (!withCap('cameras.view').length) return <Page title="Safety Monitoring"><p className="text-soft">Your role does not include cameras, photos or videos. Ask an administrator of your organisation if you need them.</p></Page>;
  return <Page title={title} {...rest} tabs={<Tabs label="Safety Monitoring" value={tab} items={[{ id: 'live', label: 'Live Cameras', href: href('monitoring/live') }, { id: 'photos', label: 'Photo Analysis', href: href('monitoring/photos') }, { id: 'videos', label: 'Video Analysis', href: href('monitoring/videos') }]} />} />;
};
