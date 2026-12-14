import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { API_BASE_URL } from "./api";
const TOKEN_KEY = "companion_api_token";
const AUTH_BYPASS = import.meta.env.DEV && import.meta.env.VITE_AUTH_BYPASS === "true";

type Session = { user_id: string; handle: string; display_name: string; legacy_local?: boolean };
type AuthResponse = { access_token: string; user_id: string; handle: string; display_name: string };

class AuthRequestError extends Error {
  constructor(message: string, readonly status: number) { super(message); this.name = "AuthRequestError"; }
}

async function request<T>(path: string, token?: string, body?: unknown): Promise<T> {
  if (!API_BASE_URL) throw new Error("VITE_API_BASE_URL is not configured for this production build. Set it to the HTTPS Companion OS API origin and rebuild.");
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
.auth-root{min-height:100vh;display:grid;place-items:center;padding:32px 18px;background:radial-gradient(ellipse at 15% 10%,rgba(117,91,155,.22),transparent 42%),radial-gradient(ellipse at 90% 85%,rgba(104,177,167,.14),transparent 40%),#100f18;color:#eeeaf5;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.auth-card{width:min(100%,460px);border:1px solid rgba(225,207,235,.15);border-radius:28px;padding:34px;background:linear-gradient(145deg,rgba(39,31,48,.96),rgba(24,25,36,.96));box-shadow:0 28px 90px rgba(0,0,0,.42);backdrop-filter:blur(18px)}
.auth-brand{display:flex;align-items:center;gap:12px;margin-bottom:34px}.auth-mark{width:42px;height:42px;border-radius:14px;display:grid;place-items:center;background:linear-gradient(135deg,#b9e7dc,#cda8cb);color:#1a2027;font-size:22px}.auth-brand strong{font-size:18px;letter-spacing:.02em}.auth-brand small{display:block;color:#9c96a8;font-size:10px;letter-spacing:.2em;margin-top:3px}
.auth-kicker{color:#a9d9ce;font-size:10px;font-weight:700;letter-spacing:.2em;text-transform:uppercase}.auth-card h1{font-size:30px;line-height:1.15;letter-spacing:-.04em;margin:10px 0}.auth-sub{color:#aaa5b4;font-size:13px;line-height:1.65;margin:0 0 25px}
.auth-tabs{display:grid;grid-template-columns:1fr 1fr;padding:4px;border-radius:13px;background:#171722;margin-bottom:22px}.auth-tabs button{border:0;border-radius:10px;padding:11px;background:transparent;color:#aaa5b4;font-weight:650;cursor:pointer}.auth-tabs button[aria-selected=true]{background:#343040;color:#f6edf7;box-shadow:0 2px 10px #0003}
.auth-form{display:grid;gap:14px}.auth-field{display:grid;gap:7px}.auth-field label{font-size:12px;color:#d7d0df;font-weight:600}.auth-field input{width:100%;box-sizing:border-box;border:1px solid #484052;background:#15151f;color:#f5f1f8;border-radius:12px;padding:13px 14px;font:inherit;font-size:14px;outline:none}.auth-field input:focus{border-color:#a9d9ce;box-shadow:0 0 0 3px #a9d9ce22}.auth-field input::placeholder{color:#777181}
.auth-note{border:1px solid #6f5d79;background:#33283b88;color:#c9bfce;border-radius:12px;padding:12px;font-size:11px;line-height:1.6}.auth-error{border:1px solid #a85d6b;background:#48232e88;color:#ffdce2;border-radius:11px;padding:11px 12px;font-size:12px;line-height:1.5}.auth-success{border:1px solid #5c9e8d;background:#1d453d88;color:#d4fff0;border-radius:11px;padding:11px 12px;font-size:12px;line-height:1.5;overflow-wrap:anywhere}
.auth-submit{border:0;border-radius:13px;padding:14px;background:linear-gradient(100deg,#a9dfd1,#c6a8c9);color:#182126;font-weight:800;font-size:14px;cursor:pointer;margin-top:4px}.auth-submit:disabled{opacity:.55;cursor:wait}.auth-foot{border-top:1px solid #ffffff15;margin-top:23px;padding-top:17px;color:#888393;font-size:10px;line-height:1.6}.auth-inline{border:0;background:none;color:#b9e6dc;text-decoration:underline;cursor:pointer;padding:0;font:inherit}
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
    if (!API_BASE_URL) { setError("This deployment is missing VITE_API_BASE_URL. Configure the HTTPS API origin and rebuild; your saved session has been preserved."); return; }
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
