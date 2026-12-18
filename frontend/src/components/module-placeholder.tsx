type Props = { title: string; description: string; eyebrow?: string };

export function ModulePlaceholder({ title, description, eyebrow = "NEXOVA WORKSPACE" }: Props) {
  return <div className="space-y-8">
    <header className="flex flex-wrap items-end justify-between gap-5">
      <div><p className="mb-3 text-[10px] font-semibold uppercase tracking-[.2em] text-violet-300">{eyebrow}</p><h1 className="text-3xl font-semibold tracking-tight text-slate-50 md:text-[34px]">{title}</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">{description}</p></div>
      <span className="rounded-full border border-border bg-white/[.025] px-3 py-1.5 text-[11px] text-slate-400">Foundation preview</span>
    </header>
    <section className="glass-card quiet-grid relative min-h-[330px] overflow-hidden rounded-2xl p-7 md:p-10">
      <div className="pointer-events-none absolute -right-20 -top-28 h-72 w-72 rounded-full bg-violet-500/[.08] blur-3xl" />
      <div className="relative flex min-h-[260px] max-w-xl flex-col justify-center">
        <span className="mb-5 grid h-11 w-11 place-items-center rounded-xl border border-violet-300/15 bg-violet-400/[.08] text-lg text-violet-200">✦</span>
        <h2 className="text-lg font-medium text-slate-100">A clear foundation for what comes next</h2>
        <p className="mt-2 text-sm leading-6 text-slate-400">This module route and shared workspace shell are ready. Product functionality will be added when its data sources and behavior are defined.</p>
        <p className="mt-6 text-[11px] text-slate-500">No connected services or generated insights are being represented here.</p>
      </div>
    </section>
  </div>;
}
