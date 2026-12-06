import { useEffect, useState } from "react";
import { Activity, BrainCircuit, GitBranch, GraduationCap, Lightbulb, RefreshCw, Workflow } from "lucide-react";
import { api } from "../api";

type HubData = { generated_at: string; memories: any[]; work_items: any[]; recent_conversations: any[]; recent_workflows: any[] };
export default function IntelligenceHub({ onError }: { onError: (message: string) => void }) {
  const [context, setContext] = useState<HubData | null>(null);
  const [graph, setGraph] = useState<any>({ nodes: [], edges: [] });
  const [plan, setPlan] = useState<any[]>([]);
  const [recommendations, setRecommendations] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [agentOps, setAgentOps] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [skill, setSkill] = useState("");
  const [score, setScore] = useState("70");
  const [notes, setNotes] = useState("");
  const refresh = async () => {
    setBusy(true);
    try {
      const [c, g, p, r, h, a] = await Promise.all([
        api.get<HubData>("/api/v1/intelligence/context"), api.get<any>("/api/v1/intelligence/knowledge-graph"),
        api.get<any>("/api/v1/intelligence/learning/adaptive-plan"), api.get<any>("/api/v1/intelligence/recommendations"),
        api.get<any>("/api/v1/intelligence/operations/health"), api.get<any>("/api/v1/intelligence/agents/operations")
      ]);
      setContext(c); setGraph(g); setPlan(p.plans || []); setRecommendations(r.recommendations || []); setHealth(h); setAgentOps(a);
    } catch (e: any) { onError(e.message); } finally { setBusy(false); }
  };
  useEffect(() => { void refresh(); }, []);
  const record = async () => {
    if (!skill.trim()) return;
    try { await api.post("/api/v1/intelligence/learning/evidence", { skill: skill.trim(), score: Number(score), evidence_type: "manual_assessment", notes }); setSkill(""); setNotes(""); await refresh(); }
    catch (e: any) { onError(e.message); }
  };
  return <><div className="page-heading"><div><div className="eyebrow">CROSS-MODULE CONTEXT · LEARNING · EXECUTION</div><h1>Intelligence Hub</h1><p>A shared operational view across memory, projects, learning and agent workflows.</p></div><button className="secondary-button" onClick={refresh} disabled={busy}><RefreshCw size={14}/> Refresh</button></div>
    <div className="dashboard-grid">
      <section className="surface-card"><div className="section-row"><div><div className="eyebrow">PERSONAL CONTEXT</div><h3><BrainCircuit size={17}/> Memory snapshot</h3></div><b>{context?.memories.length || 0}</b></div>{context?.memories.length ? context.memories.map((m:any)=><article className="hub-row" key={m.id}><b>{m.category}</b><p>{m.content}</p><small>Importance {m.importance} · {m.tags?.join(" · ")}</small></article>):<p className="muted">No memories recorded yet.</p>}</section>
      <section className="surface-card"><div className="section-row"><div><div className="eyebrow">ADAPTIVE ACADEMY</div><h3><GraduationCap size={17}/> Learning recommendations</h3></div><b>{plan.length}</b></div>{plan.length ? plan.map((p:any)=><article className="hub-row" key={p.skill}><div className="section-row"><b>{p.skill}</b><span className={`state ${p.priority}`}>{p.priority}</span></div><p>{p.recommended_action.replaceAll("_", " ")}</p><small>Recent mean {p.recent_average}% · {p.sample_count} evidence sample(s) · {p.confidence} confidence</small></article>):<p className="muted">Record assessment evidence to generate skill-specific recommendations.</p>}
        <div className="hub-form"><input aria-label="Skill name" value={skill} onChange={e=>setSkill(e.target.value)} placeholder="Skill name, e.g. Binary Trees"/><input type="number" min="0" max="100" value={score} onChange={e=>setScore(e.target.value)} aria-label="Assessment score"/><input aria-label="Assessment evidence notes" value={notes} onChange={e=>setNotes(e.target.value)} placeholder="Evidence notes (optional)"/><button className="primary-button" onClick={record}>Record evidence</button></div>
      </section>
      <section className="surface-card"><div className="section-row"><div><div className="eyebrow">KNOWLEDGE STRUCTURE</div><h3><GitBranch size={17}/> Knowledge graph</h3></div><b>{graph.nodes.length} nodes · {graph.edges.length} links</b></div>{graph.nodes.length ? graph.nodes.map((n:any)=><article className="hub-row" key={n.key}><b>{n.label}</b><p>{n.description || n.kind}</p></article>):<p className="muted">The graph is ready for concept and prerequisite nodes. Existing Academy content is not automatically copied into it.</p>}</section>
      <section className="surface-card"><div className="section-row"><div><div className="eyebrow">NEXT BEST ACTIONS</div><h3><Lightbulb size={17}/> Recommendations</h3></div><b>{recommendations.length}</b></div>{recommendations.length ? recommendations.map((r:any,i:number)=><article className="hub-row" key={`${r.action}-${i}`}><b>{r.title}</b><p>{r.reason}</p><small>{r.action.replaceAll("_", " ")} · {r.confidence} confidence</small></article>):<p className="muted">No actionable recommendations right now.</p>}</section>
      <section className="surface-card"><div className="section-row"><div><div className="eyebrow">AGENT OPERATIONS</div><h3><Workflow size={17}/> Recent workflows</h3></div><b>{context?.recent_workflows.length || 0}</b></div>{context?.recent_workflows.map((w:any)=><article className="hub-row" key={w.id}><b>{w.title}</b><p>{w.status}</p><small>Workflow #{w.id}</small></article>)}{!context?.recent_workflows.length&&<p className="muted">No recent agent workflows.</p>}</section>
      <section className="surface-card"><div className="section-row"><div><div className="eyebrow">AGENT ORCHESTRATION</div><h3><Workflow size={17}/> Agent execution telemetry</h3></div><b>{agentOps?.plan_count || 0} plans</b></div><p className="muted">Tool executions: {agentOps?.tool_execution_count || 0} · Recent recorded failures: {agentOps?.recent_failures?.length || 0}</p>{Object.entries(agentOps?.plan_status_counts || {}).map(([k,v])=><article className="hub-row compact" key={k}><span>{k}</span><b>{String(v)}</b></article>)}{!agentOps?.plan_count&&<p className="muted">No agent plans recorded yet.</p>}</section>
      <section className="surface-card"><div className="section-row"><div><div className="eyebrow">SYSTEM HEALTH</div><h3><Activity size={17}/> Local operations</h3></div><span className="state">{health?.status || "checking"}</span></div><p>Database: {health?.database || "checking"}</p>{Object.entries(health?.record_counts || {}).map(([k,v])=><article className="hub-row compact" key={k}><span>{k.replaceAll("_", " ")}</span><b>{String(v)}</b></article>)}</section>
    </div>
  </>;
}
