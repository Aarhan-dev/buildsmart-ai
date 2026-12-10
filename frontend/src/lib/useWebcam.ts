import { useCallback, useEffect, useRef, useState } from 'react';

export type WebcamState = 'idle' | 'asking' | 'on' | 'denied' | 'missing' | 'busy' | 'lost' | 'unsupported' | 'error';

/**
 * One camera stream at a time. Every path that ends the stream releases the device, and a
 * request that finishes after it was superseded is stopped immediately.
 */
export function useWebcam() {
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const ticket = useRef(0);
  const [state, setState] = useState<WebcamState>('idle');
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [deviceId, setDeviceId] = useState('');

  const release = useCallback(() => {
    stream.current?.getTracks().forEach(t => { t.onended = null; t.stop(); });
    stream.current = null;
    if (video.current) video.current.srcObject = null;
  }, []);

  const listDevices = useCallback(async () => {
    try { setDevices((await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'videoinput')); } catch { /* list is a convenience */ }
  }, []);

  const start = useCallback(async (wanted?: string) => {
    const mine = ++ticket.current;
    release();
    if (!navigator.mediaDevices?.getUserMedia) { setState('unsupported'); return; }
    setState('asking');
    try {
      const s = await navigator.mediaDevices.getUserMedia({ audio: false, video: { width: { ideal: 1280 }, height: { ideal: 720 }, ...(wanted ? { deviceId: { exact: wanted } } : { facingMode: { ideal: 'environment' } }) } });
      if (mine !== ticket.current) { s.getTracks().forEach(t => t.stop()); return; }
      stream.current = s;
      const track = s.getVideoTracks()[0];
      // Fires when the device is unplugged or the permission is withdrawn.
      track.onended = () => { if (mine === ticket.current) { release(); setState('lost'); } };
      setDeviceId(track.getSettings().deviceId ?? '');
      if (video.current) { video.current.srcObject = s; await video.current.play().catch(() => undefined); }
      setState('on');
      void listDevices();
    } catch (e: any) {
      if (mine !== ticket.current) return;
      setState(({ NotAllowedError: 'denied', SecurityError: 'denied', NotFoundError: 'missing', OverconstrainedError: 'missing', NotReadableError: 'busy', AbortError: 'busy' } as Record<string, WebcamState>)[e?.name] ?? 'error');
    }
  }, [listDevices, release]);

  const stop = useCallback(() => { ticket.current++; release(); setState('idle'); }, [release]);

  useEffect(() => {
    const tickets = ticket;
    const md = navigator.mediaDevices;
    md?.addEventListener?.('devicechange', listDevices);
    return () => { md?.removeEventListener?.('devicechange', listDevices); tickets.current++; release(); };
  }, [listDevices, release]);

  return { video, state, devices, deviceId, start, stop };
}
