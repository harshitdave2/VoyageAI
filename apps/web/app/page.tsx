import Link from "next/link";

const stops = [
  ["01", "Old Jaipur", "Hawa Mahal and a stroll through Johari Bazaar"],
  ["02", "Amber Fort", "Hilltop courtyards and a lakeside walk at Jal Mahal"],
  ["03", "The Pink City", "City Palace and a slow lunch before heading home"],
];

function PinkCity() {
  return (
    <svg viewBox="0 0 560 225" className="block w-full" aria-hidden="true">
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#9eabe6" /><stop offset=".65" stopColor="#ffc397" /><stop offset="1" stopColor="#ff9870" />
        </linearGradient>
        <g id="tower">
          <path d="M-22 120V0H22V120" fill="#d96354" />
          <path d="M-24 0Q-23 -16 0 -23Q23 -16 24 0M0 -22V-32" stroke="#742f46" fill="#a34249" strokeWidth="2"/>
          <path d="M-25 1H25M-24 36H24M-24 70H24" stroke="#ffcb94" strokeWidth="3"/>
          {[0, 34, 68].map((y) => [-13, 0, 13].map((x) => (
            <path key={x + y} transform={`translate(${x} ${y})`} d="M-5 28V14Q-5 10 0 7Q5 10 5 14V28Z" fill="#66334b" stroke="#ffbc87" strokeWidth="1.6"/>
          )))}
        </g>
      </defs>
      <path fill="url(#sky)" d="M0 0H560V225H0Z"/>
      <circle cx="405" cy="86" r="47" fill="#fff0bd"/>
      <path d="M0 97L86 124L153 110L244 144L357 117L425 138L560 84V225H0Z" fill="#b5717c"/>
      <path d="M0 146L70 129L170 170L310 141L412 160L560 120V225H0Z" fill="#774960"/>
      <path d="M92 62q10 -4 17 4q6 -10 17 -9m14 -16q7 -3 12 3q4 -7 12 -6m145 30q7 -3 12 3q4 -7 12 -6" fill="none" stroke="#573955" strokeWidth="2"/>
      {Array.from({length: 13}, (_, i) => (
        <use href="#tower" key={i} x={16 + i * 44} y={72 + Math.abs(i - 6) * 17} />
      ))}
      <path d="M0 197H560V225H0Z" fill="#66334b"/>
      <path d="M0 198H560" stroke="#ffbd87" strokeWidth="4"/>
      {Array.from({length: 19}, (_, i) => (
        <path key={i} transform={`translate(${10 + 30 * i} 202)`} d="M-9 23V13Q-9 7 0 3Q9 7 9 13V23Z" fill="#321f3b" stroke="#e88a65" strokeWidth="2"/>
      ))}
    </svg>
  );
}

export default function LandingPage() {
  return (
    <main className="min-h-screen bg-[#0c1025] text-slate-100" style={{backgroundImage:"radial-gradient(ellipse at 80% 45%, #282655 0%, transparent 58%)"}}>
      <header className="mx-auto flex max-w-7xl items-center justify-between px-5 py-6 sm:px-10">
        <div className="flex items-center gap-2 text-xl font-bold tracking-tight">
          <svg viewBox="0 0 40 40" width="34" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="#fdbe8a"/><path d="M8 29L26 7L20 23Z" fill="#171635"/><path d="M26 7L30 34L20 23Z" fill="#834852"/></svg>
          <span>Voyage<span className="text-[#fdbe8a]">AI</span></span>
        </div>
        <nav className="flex items-center gap-5 text-sm font-medium">
          <Link href="/login" className="hover:underline">Sign in</Link>
          <Link href="/register" className="hidden rounded-full border border-white/25 px-5 py-2 hover:bg-white/10 sm:block">Create account</Link>
        </nav>
      </header>
      <section className="mx-auto grid max-w-7xl items-center gap-12 px-5 pb-16 pt-10 sm:px-10 lg:grid-cols-2 lg:gap-20 lg:py-24">
        <div>
          <p className="mb-6 text-xs font-semibold uppercase tracking-[.22em] text-[#fdbe8a]">India travel planner</p>
          <h1 className="text-5xl font-semibold leading-[1.04] tracking-[-.05em] sm:text-7xl">Your next trip,<br/><span className="font-serif italic text-[#ffcca5]">day by day.</span></h1>
          <p className="my-7 max-w-md text-lg leading-relaxed text-slate-300">Choose your dates, budget and travel style. Keep the route, daily stops and estimated costs together in one itinerary.</p>
          <Link className="inline-flex items-center gap-6 rounded-full bg-[#fdbe8a] px-7 py-4 font-semibold text-[#15132b] transition hover:bg-[#ffdbbe]" href="/register">Plan my trip <span aria-hidden="true">→</span></Link>
          <p className="mt-5 text-sm text-slate-400">Already planning? <Link href="/login" className="text-slate-200 underline underline-offset-4">Open my trips</Link></p>
        </div>
        <article className="overflow-hidden rounded-[28px] border border-white/15 bg-[#191d39] shadow-2xl">
          <PinkCity />
          <div className="p-6 sm:p-8">
            <div className="mb-2 flex items-center justify-between gap-3">
              <h2 className="text-2xl font-semibold tracking-tight">Delhi → Jaipur</h2>
              <span className="rounded-full bg-white/10 px-3 py-1 text-xs text-slate-200">Example</span>
            </div>
            <p className="mb-6 text-sm text-[#ffcca5]">3 days · 2 travellers · ₹30,000 budget</p>
            <ol className="space-y-5">{stops.map(([day, title, detail]) => (
              <li key={day} className="flex gap-4">
                <span className="pt-1 text-xs font-medium tracking-widest text-indigo-200">D{day}</span>
                <div><h3 className="font-semibold">{title}</h3><p className="mt-1 text-sm leading-5 text-slate-300">{detail}</p></div>
              </li>
            ))}</ol>
          </div>
        </article>
      </section>
    </main>
  );
}
