import { useEffect, useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { href } from '../../lib/router';
import { Elevation } from '../../ui/Elevation';
import { Logo, Pictogram } from '../../ui/icons';
import { cx } from '../../ui/kit';
import { ThemeToggle } from '../../ui/Theme';

const VIEWS: { who: string; head: string; see: string[] }[] = [
  { who: 'Owner', head: 'Every project, its money and what needs a decision', see: ['Cost against budget per project', 'Invoices that are overdue', 'Expenses and orders to approve', 'Open safety violations'] },
  { who: 'Project manager', head: 'The plan for your projects and where it slips', see: ['Work done compared with the calendar', 'Late, blocked and waiting tasks', 'Next milestones', 'Contractors and their delivery record'] },
  { who: 'Site supervisor', head: "Today's crew, today's work", see: ['Attendance in one sheet', 'Tasks per work zone', 'Daily report in two minutes', 'Material requests'] },
  { who: 'Safety officer', head: 'Violations from detection to sign-off', see: ['Live cameras and webcam', 'Findings waiting for review', 'Inspections and audits', 'Safety reports as PDF'] },
  { who: 'Contractor', head: 'Only your own work and payments', see: ['Tasks assigned to you', 'Instructions from site', 'Your contracts and bills', 'Violations you have to fix'] },
  { who: 'Client', head: 'Progress without phone calls', see: ['Progress and shared milestones', 'Documents shared with you', 'Your invoices', 'Requests to the team'] },
];

export const Landing = () => {
  const [on, setOn] = useState(0);
  useEffect(() => { document.title = 'SafeSite 360: run and protect construction sites'; }, []);
  const v = VIEWS[on];
  return (
    <div className="min-h-dvh bg-panel">
      <div className="grid-plate text-white">
        <header className="mx-auto flex max-w-[1240px] items-center justify-between px-5 py-5 sm:px-8"><Logo inverse /><nav className="flex items-center gap-2"><ThemeToggle className="rounded-md p-2 text-plate-soft hover:bg-white/10 hover:text-white" /><a className="whitespace-nowrap rounded-md px-3 py-2 font-semibold text-white hover:bg-white/10" href={href('login')}>Sign in</a><a className="btn bg-hivis max-[371px]:hidden text-plate hover:bg-[#ffd468]" href={href('signup')}>Create account</a></nav></header>
        <section className="mx-auto grid max-w-[1240px] items-center gap-8 px-5 pb-14 pt-8 sm:px-8 lg:grid-cols-[1fr_1.08fr] lg:pb-16">
          <div><h1 className="max-w-[15ch] text-[42px] leading-[1.04] sm:text-[58px]">Build on plan, on budget and without injuries</h1>
            <p className="mt-5 max-w-[50ch] text-[18px] leading-relaxed text-plate-soft">SafeSite 360 keeps tasks, crews, materials, money and site safety in one place, and shows each person the part that is theirs.</p>
            <div className="mt-8 flex flex-wrap gap-3"><a className="btn min-h-[46px] bg-hivis px-5 text-plate hover:bg-[#ffd468]" href={href('signup')}>Set up your organisation<ArrowRight size={18} aria-hidden="true" /></a><a className="btn min-h-[46px] border-plate-line px-5 text-white hover:bg-white/10" href={href('login')}>Sign in</a></div></div>
          <Elevation className="w-full" />
        </section>
      </div>
      <section className="mx-auto max-w-[1240px] px-5 py-16 sm:px-8">
        <h2 className="text-[32px] leading-tight">One site, a different desk for everyone</h2>
        <div className="mt-7 grid overflow-hidden rounded-xl border border-line md:grid-cols-[250px_minmax(0,1fr)]">
          <div role="tablist" aria-label="Roles" className="scroll-thin flex overflow-x-auto border-b border-line bg-sunken p-2 md:flex-col md:border-b-0 md:border-r">{VIEWS.map((x, i) => <button key={x.who} type="button" role="tab" aria-selected={i === on} onClick={() => setOn(i)} className={cx('whitespace-nowrap rounded-md px-4 py-2.5 text-left font-medium transition-colors', i === on ? 'bg-accent text-white' : 'text-soft hover:text-ink')}>{x.who}</button>)}</div>
          <div key={on} className="page-in p-6 sm:p-9"><h3 className="max-w-[26ch] text-[26px] leading-tight">{v.head}</h3><ul className="mt-5 grid gap-x-8 sm:grid-cols-2">{v.see.map(s => <li key={s} className="border-t border-line py-3 text-[16px]">{s}</li>)}</ul></div>
        </div>
      </section>
      <section className="border-y border-line bg-page"><div className="mx-auto grid max-w-[1240px] gap-x-14 gap-y-10 px-5 py-16 sm:px-8 lg:grid-cols-[1fr_1.25fr]">
        <div><h2 className="text-[32px] leading-tight">Cameras that raise a hand, people who decide</h2><p className="mt-4 max-w-[54ch] text-[16.5px] text-soft">A webcam, site camera, photo or video is checked for missing protective equipment on each person, and for people in restricted zones. A finding is a prompt to look. Harnesses, edges and machinery are still reported by your team.</p>
          <div className="mt-6 flex flex-wrap gap-5">{(['helmet', 'vest', 'gloves', 'goggles'] as const).map(i => <span key={i} className="flex flex-col items-center gap-1.5 text-[13.5px] capitalize text-soft"><Pictogram name={i} size={46} />{i}</span>)}</div></div>
        <ol className="border-t border-line">{[['Detect or report', 'Several frames must agree before a camera raises a violation. Anyone can also report one with a photo.'], ['Review', 'A person confirms it, rejects it, or asks for a check on site.'], ['Assign', 'Someone gets the corrective action and a due date.'], ['Verify and close', 'The fix is checked before the record closes, and every step stays on file.']].map(([t, d], i) => <li key={t} className="grid grid-cols-[44px_1fr] border-b border-line py-4"><span className="figure text-[24px] leading-none text-accent">{i + 1}</span><span><strong className="font-head text-[19px] font-semibold">{t}</strong><span className="block text-soft">{d}</span></span></li>)}</ol>
      </div></section>
      <footer className="mx-auto flex max-w-[1240px] flex-wrap justify-between gap-3 px-5 py-8 text-[14px] text-soft sm:px-8"><span>SafeSite 360 by BuildSmart</span><span>It supports, and does not replace, the inspections your local regulations require.</span></footer>
    </div>);
};
