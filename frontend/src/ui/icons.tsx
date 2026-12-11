import React from 'react';

/** Own pictograms in the manner of ISO 7010 mandatory signs: white shape on a blue disc. */
const GLYPHS: Record<string, React.ReactNode> = {
  helmet: <path d="M7 19.5v-1.2a9 9 0 0 1 6-8.5v4.4h1.4V9h3.2v5.2H19V9.8a9 9 0 0 1 6 8.5v1.2ZM5.5 20.7h21v2.2h-21Z" />,
  vest: <path d="M11 7.5 14 9l2 4.5L18 9l3-1.5 3 2.6-1.6 5V25h-5.7V14.8h-1.4V25H9.6v-9.9L8 10.1Zm-.2 10.3v2h3.7v-2Zm6.7 0v2h3.7v-2Z" fillRule="evenodd" />,
  gloves: <path d="M11 25v-5.6l-2.6-4.7 1.7-1 2.2 2.9V8.6h1.9v6.2h.9V7h2v7.8h.9V7.8h1.9v7.4h.9V10h1.8v9.6L21.2 22v3Z" />,
  goggles: <path d="M7 12.5h18l2 2.2v3.6l-2 2.7h-5.4L17.4 18h-2.8l-2.2 3H7l-2-2.7v-3.6Zm1.4 2v4.2h3.1l2-2.7v-1.5Zm10.1 0V16l2 2.7h3.1v-4.2Z" fillRule="evenodd" />,
  boots: <path d="M11.5 7.5h7v8.8l5.6 2.9c1 .5 1.4 1.2 1.4 2.3v.7H10.2v-6Zm-1.3 15.9h15.3v2H10.2Z" />,
};

export const Pictogram: React.FC<{ name: string; size?: number; muted?: boolean; title?: string }> = ({ name, size = 28, muted, title }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" role={title ? 'img' : undefined} aria-label={title} aria-hidden={title ? undefined : true} className="shrink-0">
    <circle cx="16" cy="16" r="16" fill={muted ? '#a9b3c4' : 'var(--background-color-accent)'} />
    <g fill="#fff">{GLYPHS[name]}</g>
  </svg>
);

/** A hard hat whose brim is the level line of a survey mark. */
export const Mark: React.FC<{ size?: number }> = ({ size = 30 }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" className="shrink-0">
    <rect width="32" height="32" rx="7.5" fill="#ffc53d" />
    <path d="M7.6 19.2v-.9a8.4 8.4 0 0 1 5.3-7.8v4.6h1.5V9.7h3.2v5.4h1.5v-4.6a8.4 8.4 0 0 1 5.3 7.8v.9Z" fill="#0e1a38" />
    <path d="M5.4 20.9h21.2v2.3H5.4Z" fill="#0e1a38" />
  </svg>
);
export const Logo: React.FC<{ inverse?: boolean }> = ({ inverse }) => (
  <span className="inline-flex items-center gap-2.5"><Mark /><span className={`whitespace-nowrap font-head text-[20px] font-semibold leading-none ${inverse ? 'text-white' : 'text-ink'}`}>SafeSite 360</span></span>
);
