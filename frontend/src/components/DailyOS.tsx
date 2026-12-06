import { useEffect, useState } from "react";
import { Activity, CalendarDays, Clock3, Lightbulb, Plus, RefreshCw, ShieldCheck, Target, TrendingUp } from "lucide-react";
import { api } from "../api";

type DailyOSProps = { onError: (message: string) => void; onNotice: (message: string) => void; onNavigate: (section: any) => void };
const emptyProfile = { display_name: "", experience_level: "beginner", interests: "", preferred_learning_modes: ["practice"], available_minutes_per_day: 90, available_days: [0,1,2,3,4,5,6], constraints: [] as string[] };
export default function DailyOS({ onError, onNotice, onNavigate }: DailyOSProps) {
  const [consent, setConsent] = useState<any>({ analytics_enabled: false, retention_days: 365 });
  const [profile, setProfile] = useState<any>(emptyProfile);
  const [goals, setGoals] = useState<any[]>([]);
  const [state, setState] = useState<any>(null);
  const [activity, setActivity] = useState<any[]>([]);
  const [recommendation, setRecommendation] = useState<any>(null);
  const [schedule, setSchedule] = useState<any>(null);
  const [evaluation, setEvaluation] = useState<any>(null);
  const [modelEvaluation, setModelEvaluation] = useState<any>(null);
  const [goalTitle, setGoalTitle] = useState("");
  const [goalTags, setGoalTags] = useState("");
  const [busy, setBusy] = useState(false);
  const [focusStartedAt, setFocusStartedAt] = useState<number | null>(null);
  const [focusElapsed, setFocusElapsed] = useState(0);
  useEffect(() => { if (focusStartedAt === null) return; const timer = window.setInterval(() => setFocusElapsed(Math.floor((Date.now() - focusStartedAt) / 1000)), 1000); return () => window.clearInterval(timer); }, [focusStartedAt]);

  const refresh = async () => {
    setBusy(true);
    try {
      const [c, p, g, s, a, sc, me] = await Promise.all([
        api.get<any>("/api/v1/daily-os/consent"),
        api.get<any>("/api/v1/daily-os/profile"),
        api.get<any[]>("/api/v1/daily-os/goals"),
        api.get<any>("/api/v1/daily-os/learner-state"),
        api.get<any[]>("/api/v1/daily-os/activity?days=30&limit=100"),
        api.get<any>("/api/v1/daily-os/schedule"),
        api.get<any>("/api/v1/daily-os/model/evaluation")
      ]);
      setConsent(c);
      setProfile({ ...emptyProfile, ...p, interests: (p.interests || []).join(", ") });
      setGoals(g);
      setState(s);
      setActivity(a);
      setSchedule(sc);
      setModelEvaluation(me);
    } catch (e: any) { onError(e.message); }
    finally { setBusy(false); }
  };
  useEffect(() => { void refresh(); }, []);

  const updateConsent = async (enabled: boolean) => {
    try {
      const result = await api.put<any>("/api/v1/daily-os/consent", { analytics_enabled: enabled, retention_days: consent.retention_days || 365, policy_version: "daily-os-v1" });
      setConsent(result);
      if (!enabled) { setActivity([]); setState(null); setRecommendation(null); setSchedule(null); }
      else await refresh();
      onNotice(enabled ? "Behavioural evidence collection enabled." : "Behavioural evidence collection disabled.");
    } catch (e: any) { onError(e.message); }
  };
  const saveRetention = async (days: number) => {
    try {
      const result = await api.put<any>("/api/v1/daily-os/consent", {
        analytics_enabled: consent.analytics_enabled,
        retention_days: days,
        policy_version: "daily-os-v1"
      });
      setConsent(result);
      onNotice(`Behavioural evidence retention set to ${days} days.`);
    } catch (e: any) { onError(e.message); }
  };
  const exportPrivacyData = () => {
    const payload = {
      exported_at: new Date().toISOString(),
      product: "Companion OS",
      scope: "Current principal's learner profile, goals, consent and currently visible 30-day activity evidence",
      consent,
      profile,
      goals,
      activity
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `companion-os-data-export-${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    onNotice("Your visible learner data export has been prepared.");
  };
  const erasePrivacyData = async () => {
    if (!window.confirm("Permanently delete this principal's behavioural activity evidence, derived recommendations, schedules and trained learner model? This cannot be undone.")) return;
    try {
      const result = await api.delete<any>("/api/v1/daily-os/activity");
      setConsent((current: any) => ({ ...current, analytics_enabled: false }));
      setActivity([]);
      setState(null);
      setRecommendation(null);
      setSchedule(null);
      setModelEvaluation({ trained: false, reason: "Model removed with behavioural evidence." });
      setFocusStartedAt(null);
      setFocusElapsed(0);
      onNotice(`Activity data erased. ${result.normalized_events_deleted + result.legacy_events_deleted} event records removed; collection disabled.`);
      await refresh();
    } catch (e: any) { onError(e.message); }
  };
  const saveProfile = async () => {
    try {
      const payload = { ...profile, interests: String(profile.interests || "").split(",").map((x: string) => x.trim()).filter(Boolean) };
      const result = await api.put<any>("/api/v1/daily-os/profile", payload);
      setProfile({ ...result, interests: (result.interests || []).join(", ") });
      onNotice("Learner profile saved.");
    } catch (e: any) { onError(e.message); }
  };
  const addGoal = async () => {
    if (!goalTitle.trim()) return;
    try {
      await api.post("/api/v1/daily-os/goals", { title: goalTitle.trim(), priority: "high", skill_tags: goalTags.split(",").map(x => x.trim()).filter(Boolean) });
      setGoalTitle(""); setGoalTags(""); await refresh(); onNotice("Learning goal created.");
    } catch (e: any) { onError(e.message); }
  };
  const getRecommendation = async () => {
    try { setRecommendation(await api.get<any>("/api/v1/daily-os/next-action")); }
    catch (e: any) { onError(e.message); }
  };
  const sendFeedback = async (feedback: string) => {
    if (!recommendation?.recommendation_id) return;
    try {
      await api.post(`/api/v1/daily-os/recommendations/${recommendation.recommendation_id}/feedback`, { feedback });
      onNotice("Recommendation feedback saved."); setRecommendation(null); await refresh();
    } catch (e: any) { onError(e.message); }
  };
  const generateSchedule = async () => {
    try { const result = await api.post<any>("/api/v1/daily-os/schedule/generate"); setSchedule(result); onNotice("Adaptive schedule generated."); }
    catch (e: any) { onError(e.message); }
  };
  const scheduleFeedback = async (item: any, feedback: string) => {
    if (!schedule?.schedule_id) return;
    try { const result = await api.post<any>(`/api/v1/daily-os/schedule/${schedule.schedule_id}/items/${encodeURIComponent(item.id)}/feedback`, { feedback }); setSchedule({ schedule_id: result.schedule_id, ...result.schedule }); await refresh(); }
    catch (e: any) { onError(e.message); }
  };
  const evaluate = async () => { try { setEvaluation(await api.get<any>("/api/v1/daily-os/recommendations/evaluation")); } catch (e: any) { onError(e.message); } };
  const trainModel = async () => { try { const result = await api.post<any>("/api/v1/daily-os/model/train"); setModelEvaluation({ trained: true, ...result }); onNotice("Learner assessment model trained and evaluated on a chronological holdout."); } catch (e: any) { onError(e.message); } };
  const startFocus = async () => {
    if (!consent.analytics_enabled) { onError("Enable behavioural evidence collection before recording a focus session."); return; }
    try {
      await api.post("/api/v1/daily-os/activity", { source: "daily_os", activity_type: "focus_session", action: "focus_session_started", outcome: "started" });
      setFocusStartedAt(Date.now()); setFocusElapsed(0); onNotice("Focus session started.");
    } catch (e: any) { onError(e.message); }
  };
  const finishFocus = async (outcome: "completed" | "abandoned") => {
    if (focusStartedAt === null) return;
    const duration = Math.max(1, Math.floor((Date.now() - focusStartedAt) / 1000));
    try {
      await api.post("/api/v1/daily-os/activity", { source: "daily_os", activity_type: "focus_session", action: outcome === "completed" ? "focus_session_completed" : "focus_session_abandoned", outcome, duration_seconds: Math.min(86400, duration), skill_tags: String(profile.interests || "").split(",").map((x: string) => x.trim()).filter(Boolean).slice(0, 20) });
      setFocusStartedAt(null); setFocusElapsed(0); await refresh(); onNotice(outcome === "completed" ? "Focus session recorded." : "Focus session ended and marked abandoned.");
    } catch (e: any) { onError(e.message); }
  };
  const skills = Object.entries(state?.skills || {}) as [string, any][];
  const blocks = (schedule?.days || []).flatMap((day: any) => (day.blocks || []).map((block: any) => ({ ...block, date: day.date })));

  return <div className="daily-os-page">
    <div className="page-heading"><div><div className="eyebrow">PERSONAL INTELLIGENCE · LEARNER STATE · ADAPTIVE PLAN</div><h1>Daily OS</h1><p>A consent-first operating layer that turns verified activity into explainable next steps.</p></div><button className="secondary-button" onClick={refresh} disabled={busy}><RefreshCw size={14}/> Refresh</button></div>
    <section className="surface-card daily-os-consent"><div><div className="eyebrow">PRIVACY CONTROL</div><h3><ShieldCheck size={17}/> Behavioural evidence</h3><p>Collection is off by default. Only compact learning signals are stored; chat transcripts, source code and lesson content are excluded.</p><small className="micro-note">Retention policy is principal-scoped. Revoking consent stops new collection; erasure permanently removes existing activity evidence and its derived learner artefacts.</small></div><div className="daily-os-consent-actions"><span className={consent.analytics_enabled ? "state active" : "state"}>{consent.analytics_enabled ? "OPTED IN" : "DISABLED"}</span><button className={consent.analytics_enabled ? "secondary-button" : "primary-button"} onClick={() => updateConsent(!consent.analytics_enabled)}>{consent.analytics_enabled ? "Disable collection" : "Enable collection"}</button></div><div className="daily-os-privacy-actions"><label className="daily-os-field">Keep behavioural evidence<select aria-label="Evidence retention period" value={consent.retention_days || 365} onChange={e => saveRetention(Number(e.target.value))}><option value={30}>30 days</option><option value={90}>90 days</option><option value={180}>180 days</option><option value={365}>365 days</option><option value={730}>2 years</option><option value={1095}>3 years</option><option value={3650}>10 years</option></select></label><div className="daily-os-feedback"><button className="secondary-button" onClick={exportPrivacyData}>Export visible data</button><button className="text-button danger-text" onClick={erasePrivacyData}>Erase activity data</button></div></div></section>
    <div className="daily-os-kpis">
      <article className="surface-card"><Activity size={17}/><b>{state?.event_count ?? "—"}</b><small>Evidence events · 90 days</small></article>
      <article className="surface-card"><TrendingUp size={17}/><b>{state?.active_days ?? "—"}</b><small>Active days</small></article>
      <article className="surface-card"><Clock3 size={17}/><b>{state?.minutes_recorded ?? "—"}</b><small>Recorded minutes</small></article>
      <article className="surface-card"><Target size={17}/><b>{skills.length}</b><small>Tracked skills</small></article>
    </div>
    <div className="daily-os-grid">
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">LEARNER CONFIGURATION</div><h3>Your learning profile</h3></div></div>
        <label className="daily-os-field">Display name<input value={profile.display_name || ""} onChange={e=>setProfile({...profile,display_name:e.target.value})} placeholder="Your name"/></label>
        <label className="daily-os-field">Experience level<select value={profile.experience_level || "beginner"} onChange={e=>setProfile({...profile,experience_level:e.target.value})}><option value="exploring">Exploring</option><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></label>
        <label className="daily-os-field">Interests<input value={profile.interests || ""} onChange={e=>setProfile({...profile,interests:e.target.value})} placeholder="Python, DSA, system design"/></label>
        <label className="daily-os-field">Available minutes per day<input type="number" min="15" max="960" value={profile.available_minutes_per_day || 90} onChange={e=>setProfile({...profile,available_minutes_per_day:Number(e.target.value)})}/></label>
        <button className="primary-button full" onClick={saveProfile}>Save learner profile</button>
      </section>
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">GOAL ALIGNMENT</div><h3>Active outcomes</h3></div><b>{goals.length}</b></div>
        {goals.map(goal=><article className="hub-row" key={goal.id}><b>{goal.title}</b><p>{goal.description || "Learner-defined goal"}</p><small>{(goal.skill_tags || []).join(" · ") || "No skill tags"} · {goal.priority}</small></article>)}
        {!goals.length && <p className="muted">Create a goal to give recommendations a clear direction.</p>}
        <div className="daily-os-field"><input aria-label="Learning goal title" value={goalTitle} onChange={e=>setGoalTitle(e.target.value)} placeholder="e.g. Build a full-stack project"/><input aria-label="Learning goal skill tags" value={goalTags} onChange={e=>setGoalTags(e.target.value)} placeholder="Skill tags, comma-separated"/><button className="secondary-button" onClick={addGoal}><Plus size={14}/> Add goal</button></div>
      </section>
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">NEXT BEST ACTION</div><h3><Lightbulb size={17}/> Explainable recommendation</h3></div><button className="secondary-button" onClick={getRecommendation}>Find next action</button></div>
        {recommendation ? <><h3>{recommendation.title}</h3><p>{recommendation.description}</p><p className="muted">{recommendation.reason}</p><small>{recommendation.estimated_minutes} min · {recommendation.confidence} confidence</small><div className="daily-os-feedback"><button className="primary-button" onClick={()=>onNavigate(recommendation.workflow_target?.section || "Daily OS")}>Open workflow</button><button className="secondary-button" onClick={()=>sendFeedback("helpful")}>Helpful</button><button className="secondary-button" onClick={()=>sendFeedback("too_easy")}>Too easy</button><button className="secondary-button" onClick={()=>sendFeedback("too_hard")}>Too hard</button><button className="text-button" onClick={()=>sendFeedback("not_relevant")}>Not relevant</button></div>{recommendation.alternatives?.length>0&&<div className="daily-os-alternatives"><small>OTHER RANKED ACTIONS</small>{recommendation.alternatives.map((alt:any)=><button key={alt.action_type+alt.title} onClick={()=>onNavigate(alt.workflow_target?.section || "Daily OS")}><span>{alt.title}</span><small>Rank #{alt.rank} · {alt.confidence} confidence</small></button>)}</div>}</> : <p className="muted">Generate a recommendation when you are ready; it will not execute anything automatically.</p>}
      </section>
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">SKILL ESTIMATION</div><h3>Evidence-based learner state</h3></div><span className="state">{state?.data_quality || "no evidence"}</span></div>
        {skills.length ? skills.map(([name, info])=><article className="hub-row" key={name}><div className="section-row"><b>{name}</b><span className="state">{info.mastery_status?.replaceAll("_"," ")}</span></div><div className="daily-os-meter"><i style={{width:`${Math.max(0,Math.min(100,info.average_assessment_score || 0))}%`}}/></div><small>{info.average_assessment_score == null ? "No scored assessments" : `${info.average_assessment_score}% mean`} · {info.assessment_count} assessments · {info.confidence} confidence · {info.knowledge_gap?.replaceAll("_"," ")}</small></article>) : <p className="muted">No skill-tagged activity evidence yet. Complete a connected lesson or assessment after opting in.</p>}
      </section>
      <section className="surface-card daily-os-panel daily-os-wide"><div className="section-row"><div><div className="eyebrow">ADAPTIVE SCHEDULING</div><h3><CalendarDays size={17}/> Your next seven days</h3></div><button className="primary-button" onClick={generateSchedule}>Generate schedule</button></div>
        {blocks.length ? blocks.map((item:any)=><article className="daily-os-schedule-row" key={item.id}><div><b>{item.title}</b><small>{item.date} · {item.estimated_minutes} min · {item.reason}</small></div><span className="state">{item.status}</span>{item.status==="planned"&&<div className="daily-os-feedback"><button className="text-button" onClick={()=>scheduleFeedback(item,"completed")}>Complete</button><button className="text-button" onClick={()=>scheduleFeedback(item,"missed")}>Reschedule</button><button className="text-button" onClick={()=>scheduleFeedback(item,"skipped")}>Skip</button></div>}</article>) : <p className="muted">Save a learner profile, then generate a capacity-bounded schedule. Unused time is intentionally left free.</p>}
      </section>
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">DELIBERATE PRACTICE</div><h3><Clock3 size={17}/> Focus session</h3></div><span className="state">{focusStartedAt === null ? "READY" : "IN PROGRESS"}</span></div>
        <div className="daily-os-focus-time">{String(Math.floor(focusElapsed/60)).padStart(2,"0")}:{String(focusElapsed%60).padStart(2,"0")}</div>
        <p className="muted">Record a focused work block as participation evidence. Duration never counts as skill mastery.</p>
        {focusStartedAt === null ? <button className="primary-button" onClick={startFocus} disabled={!consent.analytics_enabled}>Start focus session</button> : <div className="daily-os-feedback"><button className="primary-button" onClick={()=>finishFocus("completed")}>Complete session</button><button className="secondary-button" onClick={()=>finishFocus("abandoned")}>End early</button></div>}
      </section>
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">ACTIVITY TRAIL</div><h3>Recent evidence</h3></div><b>{activity.length}</b></div>
        {activity.slice(0,8).map(event=><article className="hub-row" key={event.id}><b>{event.action?.replaceAll("_"," ")}</b><p>{event.source} · {event.activity_type} · {event.outcome}</p><small>{event.skill_tags?.join(" · ")} · {event.occurred_at ? new Date(event.occurred_at).toLocaleString() : ""}</small></article>)}
        {!activity.length&&<p className="muted">No activity events are available. Check the consent setting.</p>}
      </section>
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">QUALITY FEEDBACK LOOP</div><h3>Recommendation evaluation</h3></div><button className="secondary-button" onClick={evaluate}>Evaluate</button></div>
        {evaluation ? <><div className="daily-os-eval-rate">{evaluation.helpful_rate == null ? "—" : `${Math.round(evaluation.helpful_rate*100)}%`}<small>helpful feedback rate</small></div><p className="muted">{evaluation.feedback_count} feedback records across {evaluation.recommendations_evaluated} recommendations.</p></> : <p className="muted">Explicit feedback helps evaluate recommendation relevance; it is not treated as proof of learning gain.</p>}
      </section>
      <section className="surface-card daily-os-panel"><div className="section-row"><div><div className="eyebrow">LEARNED ASSESSMENT MODEL</div><h3>Training & holdout evaluation</h3></div><span className="state">{modelEvaluation?.trained ? "TRAINED" : "NOT TRAINED"}</span></div>
        <p className="muted">Per-learner logistic-regression baseline. Requires at least 20 scored pass/fail assessments and explicit analytics consent.</p>
        {modelEvaluation?.trained ? <><div className="daily-os-model-metrics"><span><b>{modelEvaluation.metrics?.accuracy ?? "—"}</b><small>accuracy</small></span><span><b>{modelEvaluation.metrics?.f1 ?? "—"}</b><small>F1</small></span><span><b>{modelEvaluation.metrics?.brier_score ?? "—"}</b><small>Brier</small></span></div><small className="muted">{modelEvaluation.training?.sample_count} train · {modelEvaluation.training?.holdout_count} holdout · {modelEvaluation.trained_at}</small></> : <p className="muted">{modelEvaluation?.reason || "No model has been trained for this learner."}</p>}
        <button className="secondary-button" onClick={trainModel} disabled={!consent.analytics_enabled}>Train / retrain model</button>
        <p className="micro-note">Predictions are experimental decision support, not a mastery or certification measure. Activity erasure also removes this model.</p>
      </section>
    </div>
  </div>;
}
