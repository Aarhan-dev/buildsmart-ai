import { Monitor, Moon, Sun } from 'lucide-react';
import { setTheme, useDark, useThemeChoice, type Choice } from '../lib/theme';
import { cx } from './kit';

/** One tap between light and dark, for the top of any page. */
export const ThemeToggle: React.FC<{ className?: string }> = ({ className = 'iconbtn' }) => {
  const dark = useDark();
  return <button type="button" className={className} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'} title={dark ? 'Light mode' : 'Dark mode'} onClick={() => setTheme(dark ? 'light' : 'dark')}>{dark ? <Sun size={19} aria-hidden="true" /> : <Moon size={19} aria-hidden="true" />}</button>;
};

const CHOICES: [Choice, string, typeof Sun][] = [['light', 'Light', Sun], ['dark', 'Dark', Moon], ['device', 'Same as device', Monitor]];
export const ThemeChoice = () => {
  const on = useThemeChoice();
  return <div role="radiogroup" aria-label="Appearance" className="flex flex-wrap gap-2">{CHOICES.map(([k, label, Icon]) =>
    <button key={k} type="button" role="radio" aria-checked={on === k} onClick={() => setTheme(k)} className={cx('btn', on === k ? 'border-accent bg-tint text-accent' : 'btn-plain')}><Icon size={17} aria-hidden="true" />{label}</button>)}</div>;
};
