"use client";

import { FormEvent, useEffect, useState } from "react";

const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

type MemoryEvidence = { id?: string | null; text?: string; type?: string | null; context?: string | null };
type Integrations = { hindsight_configured: boolean; groq_configured: boolean };

async function post<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail ?? `Request failed (${response.status})`);
  return payload as T;
}

const fieldClass = "mt-2 w-full rounded-xl border border-white/10 bg-[#090d18] px-3.5 py-3 text-sm text-slate-100 outline-none transition placeholder:text-slate-600 focus:border-violet-400/60";

export default function ContentStudioPage() {
  const [brand, setBrand] = useState({ brand_id: "", brand_name: "", audience: "", tone: "", content_style: "", avoid: "" });
  const [brief, setBrief] = useState("");
  const [integrations, setIntegrations] = useState<Integrations | null>(null);
  const [verified, setVerified] = useState({ hindsightRetain: false, hindsightRecall: false, groqGeneration: false });
  const [lastActionFailed, setLastActionFailed] = useState(false);
  const [draft, setDraft] = useState("");
  const [memories, setMemories] = useState<MemoryEvidence[]>([]);
  const [feedback, setFeedback] = useState("");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetch(`${apiBaseUrl}/content-studio/status`)
      .then(async (response) => {
        if (!response.ok) throw new Error("Backend status is unavailable");
        setIntegrations((await response.json()) as Integrations);
      })
      .catch(() => setError("Cannot read Content Studio service status. Start the backend and refresh."));
  }, []);

  async function saveBrand(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setStatus(""); setLastActionFailed(false);
    try {
      await post("/content-studio/brand", brand);
      setVerified((previous) => ({ ...previous, hindsightRetain: true }));
      setStatus("Hindsight confirmed the brand information was retained.");
    } catch (cause) { setLastActionFailed(true); setError(cause instanceof Error ? cause.message : "Brand information was not confirmed in Hindsight."); }
    finally { setBusy(false); }
  }

  async function generate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setStatus(""); setDraft(""); setMemories([]); setLastActionFailed(false);
    try {
      const result = await post<{ draft: string; memories_used: MemoryEvidence[] }>("/content-studio/generate", { brand_id: brand.brand_id, brief });
      setVerified((previous) => ({ ...previous, hindsightRecall: true, groqGeneration: true }));
      setDraft(result.draft); setMemories(result.memories_used);
    } catch (cause) { setLastActionFailed(true); setError(cause instanceof Error ? cause.message : "The request could not be completed."); }
    finally { setBusy(false); }
  }

  async function saveFeedback(approved: boolean) {
    setBusy(true); setError(""); setStatus(""); setLastActionFailed(false);
    try {
      await post("/content-studio/feedback", { brand_id: brand.brand_id, draft, feedback, approved });
      setVerified((previous) => ({ ...previous, hindsightRetain: true }));
      setStatus("Hindsight confirmed the approval and feedback were retained for later interactions.");
    } catch (cause) { setLastActionFailed(true); setError(cause instanceof Error ? cause.message : "Feedback was not confirmed in Hindsight."); }
    finally { setBusy(false); }
  }

  return <main className="space-y-7">
    <header>
      <p className="mb-3 text-[10px] font-semibold uppercase tracking-[.2em] text-violet-300">NEXOVA WORKSPACE</p>
      <h1 className="text-3xl font-semibold tracking-tight text-slate-50 md:text-[34px]">Content Studio</h1>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">Save brand context, recall it for a separate brief, and review the exact Hindsight memories behind a generated post.</p>
    </header>

    <section className="glass-card rounded-2xl p-5 md:p-7" aria-label="AI service status">
      <h2 className="text-sm font-semibold text-slate-100">Service configuration</h2>
      <p className="mt-1 text-xs leading-5 text-slate-400">Configuration is checked on load. Successful operations are recorded for this page session only.</p>
      <div className="mt-4 flex flex-wrap gap-3 text-xs">
        {integrations?.hindsight_configured ? <>
          <span className="rounded-full border border-white/10 px-3 py-1.5 text-slate-300">Hindsight retain: {verified.hindsightRetain ? "Retain succeeded" : "Configured, not yet verified"}</span>
          <span className="rounded-full border border-white/10 px-3 py-1.5 text-slate-300">Hindsight recall: {verified.hindsightRecall ? "Recall succeeded" : "Configured, not yet verified"}</span>
        </> : <span className="rounded-full border border-white/10 px-3 py-1.5 text-slate-300">Hindsight: {integrations ? "not configured" : "checking"}</span>}
        <span className="rounded-full border border-white/10 px-3 py-1.5 text-slate-300">Groq: {integrations ? integrations.groq_configured ? verified.groqGeneration ? "Generation succeeded" : "Configured, not yet verified" : "not configured" : "checking"}</span>
      </div>
      {lastActionFailed && <p className="mt-3 text-xs text-rose-200">Last action failed. See the error below.</p>}
    </section>

    {error && <p role="alert" className="rounded-xl border border-rose-400/20 bg-rose-500/[.07] p-4 text-sm text-rose-200">{error}</p>}
    {status && <p role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-500/[.07] p-4 text-sm text-emerald-200">{status}</p>}

    <div className="grid gap-5 xl:grid-cols-2">
      <form onSubmit={saveBrand} className="glass-card space-y-4 rounded-2xl p-5 md:p-7">
        <div><p className="text-xs font-medium text-violet-300">01 / BRAND MEMORY</p><h2 className="mt-2 text-lg font-semibold">Brand identity</h2><p className="mt-1 text-xs text-slate-400">Saved to the configured Hindsight bank when available.</p></div>
        <label className="block text-xs text-slate-300">Brand workspace ID<input required value={brand.brand_id} onChange={(e) => setBrand({ ...brand, brand_id: e.target.value })} className={fieldClass} placeholder="e.g. studio-brand" /></label>
        {([ ["brand_name", "Brand name", "Your brand"], ["audience", "Audience", "Who do you serve?"], ["tone", "Tone", "How should the brand sound?"], ["content_style", "Preferred content style", "Short, educational, story-led…"], ["avoid", "Things to avoid", "Claims, phrases, topics…"] ] as const).map(([key, label, placeholder]) => <label key={key} className="block text-xs text-slate-300">{label}<textarea required rows={key === "brand_name" ? 1 : 2} value={brand[key]} onChange={(e) => setBrand({ ...brand, [key]: e.target.value })} className={fieldClass} placeholder={placeholder} /></label>)}
        <button disabled={busy} className="rounded-xl bg-gradient-to-r from-violet-500 to-blue-500 px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50">{busy ? "Working…" : "Save brand to Hindsight"}</button>
      </form>

      <div className="space-y-5">
        <form onSubmit={generate} className="glass-card space-y-4 rounded-2xl p-5 md:p-7">
          <div><p className="text-xs font-medium text-blue-300">02 / SEPARATE CONTENT REQUEST</p><h2 className="mt-2 text-lg font-semibold">Create a social post</h2><p className="mt-1 text-xs text-slate-400">The agent recalls brand context before asking Groq to draft.</p></div>
          <label className="block text-xs text-slate-300">Content brief<textarea required rows={5} value={brief} onChange={(e) => setBrief(e.target.value)} className={fieldClass} placeholder="What should this post communicate, and on which platform?" /></label>
          <button disabled={busy} className="rounded-xl bg-gradient-to-r from-violet-500 to-blue-500 px-4 py-2.5 text-sm font-medium text-white disabled:opacity-50">{busy ? "Recalling and drafting…" : "Recall context and generate"}</button>
        </form>

        {draft && <section className="glass-card space-y-4 rounded-2xl p-5 md:p-7">
          <div><p className="text-xs font-medium text-violet-300">03 / GENERATED DRAFT</p><h2 className="mt-2 text-lg font-semibold">Recommendation</h2></div>
          <p className="whitespace-pre-wrap rounded-xl border border-white/[.07] bg-black/20 p-4 text-sm leading-6 text-slate-200">{draft}</p>
          <div><h3 className="text-sm font-semibold">Memories used</h3><p className="mt-1 text-xs text-slate-400">Evidence returned by Hindsight for this request.</p><ul className="mt-3 space-y-2">{memories.map((memory, index) => <li key={memory.id ?? index} className="rounded-xl border border-violet-300/10 bg-violet-400/[.04] p-3 text-sm leading-5 text-slate-300">{memory.text}</li>)}</ul></div>
          <label className="block text-xs text-slate-300">Feedback<textarea rows={2} value={feedback} onChange={(e) => setFeedback(e.target.value)} className={fieldClass} placeholder="What should be kept in mind next time?" /></label>
          <div className="flex flex-wrap gap-3"><button type="button" disabled={busy} onClick={() => saveFeedback(true)} className="rounded-xl bg-emerald-500/15 px-4 py-2.5 text-sm text-emerald-200 disabled:opacity-50">Approve and remember</button><button type="button" disabled={busy} onClick={() => saveFeedback(false)} className="rounded-xl border border-white/10 px-4 py-2.5 text-sm text-slate-300 disabled:opacity-50">Send feedback and remember</button></div>
        </section>}
      </div>
    </div>
  </main>;
}
