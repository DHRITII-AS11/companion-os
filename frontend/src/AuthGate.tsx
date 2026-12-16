import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { API_BASE_URL, API_BASE_URL_ERROR } from "./api";
const TOKEN_KEY = "companion_api_token";
const AUTH_BYPASS = import.meta.env.DEV && import.meta.env.VITE_AUTH_BYPASS === "true";

type Session = { user_id: string; handle: string; display_name: string; legacy_local?: boolean };
type AuthResponse = { access_token: string; user_id: string; handle: string; display_name: string };

class AuthRequestError extends Error {
  constructor(message: string, readonly status: number) { super(message); this.name = "AuthRequestError"; }
}

async function request<T>(path: string, token?: string, body?: unknown): Promise<T> {
  if (import.meta.env.PROD && !API_BASE_URL) throw new Error(API_BASE_URL_ERROR);
  const headers = new Headers({ Accept: "application/json" });
  if (body !== undefined) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Cannot reach the Companion OS API. Check your connection and try again.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`;
    throw new AuthRequestError(detail, response.status);
  }
  return data as T;
}

const styles = `
.auth-root{min-height:100vh;display:grid;place-items:center;position:relative;isolation:isolate;overflow:hidden;padding:32px 18px;background:radial-gradient(ellipse at 18% 18%,rgba(71,115,205,.26),transparent 42%),radial-gradient(ellipse at 88% 82%,rgba(124,91,206,.2),transparent 42%),linear-gradient(145deg,#050914,#0b1832 58%,#070d1c);color:#eff5ff;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.auth-root:before,.auth-root:after{content:"";position:absolute;z-index:-1;pointer-events:none;width:65vw;height:30vw;min-height:220px;border:1px solid rgba(167,199,255,.14);border-radius:50%;filter:drop-shadow(0 0 24px rgba(102,155,255,.12));transform:rotate(-18deg)}
.auth-root:before{left:-18vw;top:44%}.auth-root:after{right:-22vw;top:18%;transform:rotate(22deg);border-color:rgba(177,157,255,.16)}
.auth-card{position:relative;width:min(100%,430px);border:1px solid rgba(190,213,255,.22);border-radius:30px;padding:32px;background:linear-gradient(145deg,rgba(18,36,72,.82),rgba(7,18,40,.84));box-shadow:0 30px 100px rgba(0,0,0,.5),inset 0 1px rgba(255,255,255,.13),0 0 60px rgba(72,119,211,.1);backdrop-filter:blur(28px) saturate(155%);-webkit-backdrop-filter:blur(28px) saturate(155%);overflow:hidden}
.auth-card:after{content:"";position:absolute;top:0;right:0;width:120px;height:120px;border-top:1px solid rgba(190,213,255,.24);border-right:1px solid rgba(190,213,255,.2);border-radius:0 29px 0 90px;pointer-events:none}
.auth-brand{display:flex;align-items:center;gap:12px;margin-bottom:27px}.auth-mark{width:42px;height:42px;border:1px solid rgba(203,222,255,.32);border-radius:15px;display:grid;place-items:center;background:linear-gradient(135deg,#8dc8ff,#a897f2);color:#0b1731;font-size:22px;box-shadow:0 0 26px rgba(111,163,255,.26)}.auth-brand strong{font-size:18px;letter-spacing:.02em}.auth-brand small{display:block;color:#9bafd2;font-size:10px;letter-spacing:.2em;margin-top:3px}
.auth-kicker{color:#a9caff;font-size:10px;font-weight:700;letter-spacing:.2em;text-transform:uppercase}.auth-card h1{font-size:29px;line-height:1.15;letter-spacing:-.045em;margin:10px 0;color:#f3f7ff}.auth-sub{color:#aab9d2;font-size:12px;line-height:1.7;margin:0 0 22px}
.auth-tabs{display:grid;grid-template-columns:1fr 1fr;padding:4px;border:1px solid rgba(190,213,255,.12);border-radius:15px;background:rgba(3,12,29,.55);margin-bottom:22px}.auth-tabs button{border:0;border-radius:11px;padding:11px;background:transparent;color:#9eafca;font-weight:650;cursor:pointer}.auth-tabs button[aria-selected=true]{background:linear-gradient(110deg,rgba(102,157,238,.28),rgba(147,125,224,.25));color:#f2f6ff;box-shadow:inset 0 0 0 1px rgba(190,213,255,.17),0 4px 15px #0003}
.auth-form{display:grid;gap:13px}.auth-field{display:grid;gap:7px}.auth-field label{font-size:12px;color:#d8e5fa;font-weight:600}.auth-field input{width:100%;box-sizing:border-box;border:1px solid rgba(184,208,255,.2);background:rgba(4,13,30,.65);color:#f5f8ff;border-radius:14px;padding:13px 14px;font:inherit;font-size:13px;outline:none}.auth-field input:focus{border-color:#91bdff;box-shadow:0 0 0 3px rgba(126,174,255,.15)}.auth-field input::placeholder{color:#7789a8}
.auth-note{border:1px solid rgba(159,190,245,.2);background:rgba(44,70,119,.22);color:#c3d1e8;border-radius:15px;padding:13px;font-size:11px;line-height:1.65}.auth-error{border:1px solid #b76c83;background:rgba(91,35,58,.55);color:#ffdce5;border-radius:13px;padding:11px 12px;font-size:12px;line-height:1.5}.auth-success{border:1px solid #69adab;background:rgba(26,79,81,.5);color:#d4fff6;border-radius:13px;padding:11px 12px;font-size:12px;line-height:1.5;overflow-wrap:anywhere}
.auth-submit{border:1px solid rgba(209,229,255,.42);border-radius:15px;padding:14px;background:linear-gradient(105deg,#91caff,#a6a0ff 62%,#c2a7ff);color:#07142b;font-weight:800;font-size:14px;cursor:pointer;margin-top:4px;box-shadow:0 8px 28px rgba(87,136,232,.25),inset 0 1px rgba(255,255,255,.65);transition:transform .2s,box-shadow .2s}.auth-submit:hover{transform:translateY(-1px);box-shadow:0 12px 34px rgba(87,136,232,.34)}.auth-submit:disabled{opacity:.55;cursor:wait}.auth-foot{border-top:1px solid rgba(190,213,255,.13);margin-top:23px;padding-top:17px;color:#8799b8;font-size:10px;line-height:1.65}.auth-inline{border:0;background:none;color:#a9cbff;text-decoration:underline;cursor:pointer;padding:0;font:inherit}
@media(max-width:480px){.auth-root{padding:18px 14px}.auth-card{padding:25px 21px;border-radius:25px}.auth-card h1{font-size:26px}}
`;

export default function AuthGate({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [handle, setHandle] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [token, setToken] = useState("");
  const [masterKey, setMasterKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [createdToken, setCreatedToken] = useState("");

  useEffect(() => {
    let active = true;
    if (import.meta.env.PROD && !API_BASE_URL) { setError(`${API_BASE_URL_ERROR} Your saved session has been preserved.`); return; }
    const saved = localStorage.getItem(TOKEN_KEY);
    if (!saved) return;
    request<Session>("/api/v1/auth/me", saved)
      .then((identity) => { if (active) setSession(identity); })
      .catch((error: unknown) => {
        const rejected = error instanceof AuthRequestError && (error.status === 401 || error.status === 403);
        if (rejected) localStorage.removeItem(TOKEN_KEY);
        if (active) setError(rejected
          ? "Your saved session expired or was revoked. Sign in again."
          : "Unable to validate your saved session because the API is temporarily unavailable. Your token has been preserved; retry when the service is reachable.");
      });
    return () => { active = false; };
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault(); setError(""); setCreatedToken(""); setBusy(true);
    try {
      if (mode === "signup") {
        const result = await request<AuthResponse>("/api/v1/auth/principals", masterKey.trim(), {
          handle: handle.trim(), display_name: displayName.trim(),
        });
        localStorage.setItem(TOKEN_KEY, result.access_token);
        setCreatedToken(result.access_token);
        setMasterKey("");
        setSession({ user_id: result.user_id, handle: result.handle, display_name: result.display_name });
      } else {
        const candidate = token.trim();
        if (!candidate) throw new Error("Enter your Companion OS access token. If this is your first visit, create a workspace first.");
        const identity = await request<Session>("/api/v1/auth/me", candidate);
        localStorage.setItem(TOKEN_KEY, candidate);
        setSession(identity);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Authentication failed. Please try again.");
    } finally { setBusy(false); }
  }

  async function logout() {
    const saved = localStorage.getItem(TOKEN_KEY);
    try { if (saved) await request("/api/v1/auth/logout", saved, {}); } catch { /* Always clear this browser session locally. */ }
    localStorage.removeItem(TOKEN_KEY); setSession(null); setToken(""); setCreatedToken("");
  }

  if (AUTH_BYPASS) return <>{children}</>;

  if (session) return <>{children}<button type="button" onClick={logout} title={`Sign out ${session.display_name}`} style={{position:"fixed",right:18,bottom:18,zIndex:9999,border:"1px solid #ffffff35",borderRadius:999,padding:"9px 14px",background:"#242331ee",color:"#e8e2ed",fontSize:11,cursor:"pointer"}}>↪ {session.display_name} · Sign out</button></>;

  return <div className="auth-root"><style>{styles}</style><main className="auth-card">
    <div className="auth-brand"><div className="auth-mark">✧</div><div><strong>companion.</strong><small>PERSONAL OPERATING SYSTEM</small></div></div>
    <div className="auth-kicker">Your space. Your progress.</div>
    <h1>{mode === "login" ? "Welcome back." : "Create your workspace."}</h1>
    <p className="auth-sub">{mode === "login" ? "Sign in with your Companion OS access token to continue learning, building and creating." : "Provision your personal identity and initialise your private learning workspace."}</p>
    <div className="auth-tabs" role="tablist" aria-label="Authentication mode">
      <button type="button" role="tab" aria-selected={mode === "login"} onClick={() => {setMode("login");setError("");}}>Sign in</button>
      <button type="button" role="tab" aria-selected={mode === "signup"} onClick={() => {setMode("signup");setError("");}}>Create account</button>
    </div>
    <form className="auth-form" onSubmit={submit}>
      {mode === "signup" ? <>
        <div className="auth-field"><label htmlFor="auth-name">Your name</label><input id="auth-name" autoComplete="name" required maxLength={120} value={displayName} onChange={e=>setDisplayName(e.target.value)} placeholder="e.g. Aman Singh"/></div>
        <div className="auth-field"><label htmlFor="auth-handle">Username</label><input id="auth-handle" autoComplete="username" required minLength={3} maxLength={32} pattern="[A-Za-z0-9][A-Za-z0-9_-]*" value={handle} onChange={e=>setHandle(e.target.value)} placeholder="aman_singh"/></div>
        <div className="auth-field"><label htmlFor="auth-master">Workspace setup key</label><input id="auth-master" type="password" autoComplete="off" required value={masterKey} onChange={e=>setMasterKey(e.target.value)} placeholder="Render API_TOKEN"/></div>
        <div className="auth-note">For this pilot, account creation is owner-provisioned using the Render master setup key (API_TOKEN). It is sent only to the API for provisioning and is never saved in this browser. Do not share this key with anyone.</div>
      </> : <>
        <div className="auth-field"><label htmlFor="auth-token">Access token</label><input id="auth-token" type="password" autoComplete="current-password" required value={token} onChange={e=>setToken(e.target.value)} placeholder="Paste your personal access token"/></div>
        <div className="auth-note">First time here? Choose <button type="button" className="auth-inline" onClick={()=>{setMode("signup");setError("");}}>Create account</button>. Your access token is issued when your workspace is created.</div>
      </>}
      {error && <div className="auth-error" role="alert">{error}</div>}
      {createdToken && <div className="auth-success" role="status">Workspace created. Your access token is saved in this browser. Keep a secure backup: <strong>{createdToken}</strong></div>}
      <button className="auth-submit" type="submit" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in securely →" : "Create my workspace →"}</button>
    </form>
    <div className="auth-foot">Secure principal authentication · Session tokens are validated by your Companion OS API. The setup key is not a daily login credential.</div>
  </main></div>;
}
