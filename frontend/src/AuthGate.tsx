import { useEffect, useState, type FormEvent, type ReactNode } from "react";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");
const TOKEN_KEY = "companion_api_token";
const AUTH_BYPASS = import.meta.env.VITE_AUTH_BYPASS === "true";
type Session = { user_id: string; handle: string; display_name: string; legacy_local?: boolean };
type AuthResult = { access_token: string; user_id: string; companion_id?: string; display_name: string };
type Mode = "login" | "register" | "verify-register" | "forgot" | "verify-reset" | "reset-password" | "show-id";

async function request<T>(path: string, token?: string, body?: unknown): Promise<T> {
  const headers = new Headers({ Accept: "application/json" });
  if (body !== undefined) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { method: body === undefined ? "GET" : "POST", headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new Error("Cannot reach Companion OS API. Check your connection and try again.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`);
  return data as T;
}

const styles = `
.auth-root{min-height:100vh;display:grid;place-items:center;padding:32px 18px;background:radial-gradient(ellipse at 15% 10%,rgba(117,91,155,.22),transparent 42%),radial-gradient(ellipse at 90% 85%,rgba(104,177,167,.14),transparent 40%),#100f18;color:#eeeaf5;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
.auth-card{width:min(100%,460px);border:1px solid rgba(225,207,235,.15);border-radius:28px;padding:34px;background:linear-gradient(145deg,rgba(39,31,48,.96),rgba(24,25,36,.96));box-shadow:0 28px 90px rgba(0,0,0,.42);backdrop-filter:blur(18px)}
.auth-brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.auth-mark{width:42px;height:42px;border-radius:14px;display:grid;place-items:center;background:linear-gradient(135deg,#b9e7dc,#cda8cb);color:#1a2027;font-size:22px}.auth-brand strong{font-size:18px}.auth-brand small{display:block;color:#b8b1c2;font-size:10px;letter-spacing:.2em;margin-top:3px}
.auth-kicker{color:#bce9dc;font-size:10px;font-weight:700;letter-spacing:.2em;text-transform:uppercase}.auth-card h1{font-size:30px;line-height:1.15;letter-spacing:-.04em;margin:10px 0}.auth-sub{color:#c4bdcd;font-size:13px;line-height:1.65;margin:0 0 24px}
.auth-tabs{display:grid;grid-template-columns:1fr 1fr;padding:4px;border-radius:13px;background:#171722;margin-bottom:22px}.auth-tabs button{border:0;border-radius:10px;padding:11px;background:transparent;color:#c4bdcd;font-weight:650;cursor:pointer}.auth-tabs button[aria-selected=true]{background:#343040;color:#fff;box-shadow:0 2px 10px #0003}
.auth-form{display:grid;gap:14px}.auth-field{display:grid;gap:7px}.auth-field label{font-size:12px;color:#e1dbe8;font-weight:600}.auth-field input{width:100%;box-sizing:border-box;border:1px solid #62586c;background:#15151f;color:#fff;border-radius:12px;padding:13px 14px;font:inherit;font-size:14px;outline:none}.auth-field input:focus{border-color:#b9e7dc;box-shadow:0 0 0 3px #a9d9ce22}.auth-field input::placeholder{color:#a39bab}
.auth-note{border:1px solid #806c89;background:#33283b88;color:#e0d7e5;border-radius:12px;padding:12px;font-size:11px;line-height:1.6}.auth-error{border:1px solid #c27683;background:#48232e88;color:#ffe6eb;border-radius:11px;padding:11px 12px;font-size:12px;line-height:1.5}
.auth-submit{border:0;border-radius:13px;padding:14px;background:linear-gradient(100deg,#a9dfd1,#c6a8c9);color:#182126;font-weight:800;font-size:14px;cursor:pointer;margin-top:4px}.auth-submit:disabled{opacity:.55;cursor:wait}.auth-link{border:0;background:transparent;color:#c8e9df;font-size:12px;cursor:pointer;padding:8px}.auth-foot{border-top:1px solid #ffffff22;margin-top:22px;padding-top:16px;color:#c4bdcd;font-size:10px;line-height:1.6}
`;

export default function AuthGate({ children }: { children: ReactNode }) {
  const [session,setSession]=useState<Session|null>(null);
  const [mode,setMode]=useState<Mode>("login");
  const [name,setName]=useState(""); const [phone,setPhone]=useState("");
  const [companionId,setCompanionId]=useState(""); const [password,setPassword]=useState("");
  const [otp,setOtp]=useState(""); const [challengeId,setChallengeId]=useState("");
  const [resetToken,setResetToken]=useState(""); const [newPassword,setNewPassword]=useState("");
  const [busy,setBusy]=useState(false); const [checking,setChecking]=useState(true); const [error,setError]=useState(""); const [notice,setNotice]=useState(""); const [issuedId,setIssuedId]=useState(""); const [newAccount,setNewAccount]=useState<AuthResult|null>(null);

  useEffect(()=>{let active=true;const saved=localStorage.getItem(TOKEN_KEY);if(!saved){setChecking(false);return;}
    request<Session>("/api/v1/auth/me",saved).then(v=>{if(active)setSession(v);}).catch(()=>localStorage.removeItem(TOKEN_KEY)).finally(()=>{if(active)setChecking(false);});
    return ()=>{active=false;};},[]);

  function changeMode(next:Mode){setMode(next);setError("");setNotice("");setOtp("");}
  async function authenticate(result:AuthResult){localStorage.setItem(TOKEN_KEY,result.access_token);const me=await request<Session>("/api/v1/auth/me",result.access_token);setSession(me);setPassword("");setNewPassword("");}
  async function submit(event:FormEvent){event.preventDefault();setBusy(true);setError("");setNotice("");
    try{
      if(mode==="login"){const result=await request<AuthResult>("/api/v1/auth/companion-login",undefined,{companion_id:companionId.trim(),password});await authenticate(result);}
      else if(mode==="register"){const result=await request<{challenge_id:string}>("/api/v1/auth/register/start",undefined,{name,phone,password});setChallengeId(result.challenge_id);changeMode("verify-register");setNotice("A verification code has been sent to your phone.");}
      else if(mode==="verify-register"){const result=await request<AuthResult>("/api/v1/auth/register/verify",undefined,{challenge_id:challengeId,otp});setIssuedId(result.companion_id??"");setNewAccount(result);changeMode("show-id");}
      else if(mode==="forgot"){const result=await request<{challenge_id:string|null}>("/api/v1/auth/password-reset/start",undefined,{companion_id:companionId.trim()});if(result.challenge_id){setChallengeId(result.challenge_id);changeMode("verify-reset");setNotice("Enter the verification code sent to your registered phone.");}else{setNotice("If the account exists and is eligible, a code has been sent. Check your phone or try again later.");}}
      else if(mode==="verify-reset"){const result=await request<{reset_token:string}>("/api/v1/auth/password-reset/verify",undefined,{challenge_id:challengeId,otp});setResetToken(result.reset_token);changeMode("reset-password");}
      else if(mode==="reset-password"){await request("/api/v1/auth/password-reset/complete",undefined,{challenge_id:challengeId,reset_token:resetToken,new_password:newPassword});changeMode("login");setNotice("Password updated. Sign in using your Companion ID and new password.");setPassword("");}
    }catch(e){setError(e instanceof Error?e.message:"Authentication failed. Please try again.");}
    finally{setBusy(false);}
  }
  async function logout(){const saved=localStorage.getItem(TOKEN_KEY);try{if(saved)await request("/api/v1/auth/logout",saved,{});}catch{/* Clear local session even if network is unavailable. */}localStorage.removeItem(TOKEN_KEY);setSession(null);}

  if(AUTH_BYPASS)return <>{children}</>;
  if(checking)return <div className="auth-root"><style>{styles}</style><main className="auth-card">Checking your secure session…</main></div>;
  if(session)return <><>{children}</><button type="button" onClick={logout} title={`Sign out ${session.display_name}`} style={{position:"fixed",right:18,bottom:18,zIndex:9999,border:"1px solid #ffffff45",borderRadius:999,padding:"9px 14px",background:"#242331ee",color:"#fff",fontSize:11,cursor:"pointer"}}>↪ {session.display_name} · Sign out</button></>;

  const title:Record<Mode,string>={login:"Welcome back.",register:"Create your account.", "verify-register":"Verify your phone.",forgot:"Recover your account.","verify-reset":"Confirm it's you.","reset-password":"Choose a new password.","show-id":"Your account is ready."};
  const subtitle:Record<Mode,string>={login:"Sign in with your Companion ID and password.",register:"Create your personal workspace with a verified phone number.", "verify-register":"Enter the 6-digit code sent to your mobile number.",forgot:"Enter your Companion ID. We’ll send a one-time code to its verified phone number.","verify-reset":"Enter the 6-digit recovery code sent to your registered phone.","reset-password":"Set a new password. Your existing sessions will be revoked.","show-id":"Save your Companion ID. You will use it every time you sign in."};
  return <div className="auth-root"><style>{styles}</style><main className="auth-card">
    <div className="auth-brand"><div className="auth-mark">✧</div><div><strong>companion.</strong><small>PERSONAL OPERATING SYSTEM</small></div></div>
    <div className="auth-kicker">Your space. Your progress.</div><h1>{title[mode]}</h1><p className="auth-sub">{subtitle[mode]}</p>
    {(mode==="login"||mode==="register")&&<div className="auth-tabs" role="tablist" aria-label="Authentication mode"><button type="button" role="tab" aria-selected={mode==="login"} onClick={()=>changeMode("login")}>Sign in</button><button type="button" role="tab" aria-selected={mode==="register"} onClick={()=>changeMode("register")}>Create account</button></div>}
    {mode==="show-id"&&<div className="auth-note">Your Companion ID<br/><strong style={{fontSize:24,letterSpacing:".08em"}}>{issuedId}</strong><br/>Keep this ID safe. It is required for future sign-ins and password recovery.</div>}
    {mode==="show-id"?<button className="auth-submit" type="button" onClick={()=>newAccount&&authenticate(newAccount)}>Continue to Companion OS →</button>:<form className="auth-form" onSubmit={submit}>
      {mode==="register"&&<div className="auth-field"><label htmlFor="auth-name">Full name</label><input id="auth-name" autoComplete="name" required maxLength={120} value={name} onChange={e=>setName(e.target.value)} placeholder="Your name"/></div>}
      {mode==="register"&&<div className="auth-field"><label htmlFor="auth-phone">Phone number</label><input id="auth-phone" type="tel" autoComplete="tel" required maxLength={16} value={phone} onChange={e=>setPhone(e.target.value)} placeholder="+919876543210"/><small>Include country code, e.g. +91 for India.</small></div>}
      {(mode==="login"||mode==="forgot")&&<div className="auth-field"><label htmlFor="auth-id">Companion ID</label><input id="auth-id" required maxLength={24} value={companionId} onChange={e=>setCompanionId(e.target.value)} placeholder="DH-XXXXXXXXXX"/></div>}
      {(mode==="login"||mode==="register")&&<div className="auth-field"><label htmlFor="auth-password">Password</label><input id="auth-password" type="password" autoComplete={mode==="register"?"new-password":"current-password"} required minLength={mode==="register"?10:1} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} placeholder={mode==="register"?"At least 10 characters":"Your password"}/></div>}
      {(mode==="verify-register"||mode==="verify-reset")&&<div className="auth-field"><label htmlFor="auth-otp">6-digit verification code</label><input id="auth-otp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" minLength={6} maxLength={6} required value={otp} onChange={e=>setOtp(e.target.value.replace(/\D/g,"").slice(0,6))} placeholder="000000"/></div>}
      {mode==="reset-password"&&<div className="auth-field"><label htmlFor="auth-new-password">New password</label><input id="auth-new-password" type="password" autoComplete="new-password" minLength={10} maxLength={128} required value={newPassword} onChange={e=>setNewPassword(e.target.value)} placeholder="At least 10 characters"/></div>}
      {mode==="register"&&<div className="auth-note">Your Companion ID is generated after phone verification. OTP expires in 5 minutes. Aadhaar or biometric data is not collected.</div>}
      {error&&<div className="auth-error" role="alert">{error}</div>}{notice&&<div className="auth-note" role="status">{notice}</div>}
      <button className="auth-submit" type="submit" disabled={busy}>{busy?"Please wait…":mode==="login"?"Sign in securely →":mode==="register"?"Send verification code →":mode==="verify-register"?"Verify & create account →":mode==="forgot"?"Send recovery code →":mode==="verify-reset"?"Verify recovery code →":"Update password →"}</button>
    </form>
    {mode==="verify-register"&&<button className="auth-link" type="button" disabled={busy} onClick={async()=>{setBusy(true);setError("");try{const result=await request<{challenge_id:string}>("/api/v1/auth/register/resend",undefined,{challenge_id:challengeId});setChallengeId(result.challenge_id);setNotice("A new verification code has been sent.");}catch(e){setError(e instanceof Error?e.message:"Unable to resend code.");}finally{setBusy(false);}}}>Resend verification code</button>}\n    {mode==="login"&&<button className="auth-link" type="button" onClick={()=>changeMode("forgot")}>Forgot password?</button>}
    {(mode==="forgot"||mode==="verify-reset"||mode==="reset-password")&&<button className="auth-link" type="button" onClick={()=>changeMode("login")}>Back to sign in</button>}
    {(mode==="verify-register"||mode==="verify-reset")&&<button className="auth-link" type="button" onClick={()=>changeMode(mode==="verify-register"?"register":"forgot")}>Use a different {mode==="verify-register"?"number":"account"}</button>}
    <div className="auth-foot">Passwords are PBKDF2-hashed on the server. OTPs are single-use, expire after 5 minutes, and are never returned by production APIs. Phone numbers are encrypted at rest.</div>
  </main></div>;
}
