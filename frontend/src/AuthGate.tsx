import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { API_BASE_URL, API_BASE_URL_ERROR } from "./api";
const TOKEN_KEY = "companion_api_token";
const AUTH_BYPASS = import.meta.env.DEV && import.meta.env.VITE_AUTH_BYPASS === "true";
type Session = { user_id: string; handle: string; display_name: string };
type IdentityResponse = { access_token: string; user_id: string; companion_id: string; display_name: string; emergency_access_code?: string; recovery_code?: string; expires_in?: number };
type Device = { device_id: string; name: string; status: string; created_at: string; last_used_at: string | null };

class AuthRequestError extends Error {
  constructor(message: string, readonly status: number) { super(message); this.name = "AuthRequestError"; }
}

async function request<T>(path: string, method = "GET", body?: unknown, token?: string): Promise<T> {
  if (import.meta.env.PROD && !API_BASE_URL) throw new Error(API_BASE_URL_ERROR);
  const headers = new Headers({ Accept: "application/json" });
  if (body !== undefined) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try { response = await fetch(`${API_BASE_URL}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) }); }
  catch { throw new Error("Cannot reach Companion OS API. Check the backend URL and connection."); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new AuthRequestError(typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`, response.status);
  return data as T;
}

const styles = `
.auth-root{min-height:100vh;display:grid;place-items:center;padding:30px 16px;background:radial-gradient(ellipse at 15% 10%,#755b9b38,transparent 42%),radial-gradient(ellipse at 90% 85%,#68b1a729,transparent 40%),#100f18;color:#eeeaf5;font-family:Inter,system-ui,sans-serif}
.auth-card{width:min(100%,470px);border:1px solid #e1cfeb26;border-radius:26px;padding:32px;background:linear-gradient(145deg,#271f30f5,#181924f5);box-shadow:0 28px 90px #0007;backdrop-filter:blur(18px)}
.auth-brand{display:flex;align-items:center;gap:12px;margin-bottom:28px}.auth-mark{width:42px;height:42px;border-radius:14px;display:grid;place-items:center;background:linear-gradient(135deg,#b9e7dc,#cda8cb);color:#1a2027;font-size:22px}.auth-brand small{display:block;color:#aaa1b2;font-size:10px;letter-spacing:.18em;margin-top:3px}
.auth-card h1{font-size:29px;margin:8px 0}.auth-sub{color:#bdb5c5;font-size:13px;line-height:1.6;margin:0 0 22px}
.auth-tabs{display:flex;gap:6px;padding:4px;border-radius:12px;background:#171722;margin-bottom:20px}.auth-tabs button{flex:1;border:0;border-radius:9px;padding:10px;background:transparent;color:#c3bacb;cursor:pointer}.auth-tabs button[aria-selected=true]{background:#40364b;color:#fff}
.auth-form{display:grid;gap:13px}.auth-field{display:grid;gap:6px}.auth-field label{font-size:12px;color:#e0d9e6;font-weight:650}.auth-field input{box-sizing:border-box;width:100%;border:1px solid #51485b;background:#15151f;color:#fff;border-radius:11px;padding:13px;font:inherit;font-size:14px}.auth-field input:focus{outline:2px solid #a9d9ce88;border-color:#a9d9ce}.auth-field input::placeholder{color:#92899b}
.auth-note{border:1px solid #8d789b88;background:#33283b88;color:#e0d4e6;border-radius:11px;padding:11px;font-size:11px;line-height:1.55;overflow-wrap:anywhere}.auth-error{border:1px solid #c56d7a;background:#48232e;color:#ffe0e5;border-radius:10px;padding:11px;font-size:12px}.auth-success{border:1px solid #5c9e8d;background:#1d453d;color:#d4fff0;border-radius:10px;padding:11px;font-size:12px;overflow-wrap:anywhere}
.auth-submit,.auth-action{border:0;border-radius:12px;padding:13px;background:linear-gradient(100deg,#a9dfd1,#c6a8c9);color:#182126;font-weight:800;cursor:pointer}.auth-submit:disabled{opacity:.55}.auth-link{border:0;background:none;color:#b9e6dc;text-decoration:underline;cursor:pointer;font:inherit;padding:0}.auth-foot{border-top:1px solid #ffffff20;margin-top:20px;padding-top:15px;color:#aaa2b0;font-size:10px;line-height:1.6}
`;

export default function AuthGate({ children }: { children: ReactNode }) {
  const [session,setSession]=useState<Session|null>(null);
  const [mode,setMode]=useState<"login"|"signup"|"recover"|"emergency"|"code">("login");
  const [companionId,setCompanionId]=useState("");
  const [name,setName]=useState("");
  const [phone,setPhone]=useState("");
  const [dateOfBirth,setDateOfBirth]=useState("");
  const [emergencyAccessCode,setEmergencyAccessCode]=useState("");
  const [recoveryCode,setRecoveryCode]=useState("");
  const [recoveryStatement,setRecoveryStatement]=useState("");
  const [recoveryResultPath,setRecoveryResultPath]=useState("/api/v1/identity/recovery/result");
  const [password,setPassword]=useState("");
  const [confirmPassword,setConfirmPassword]=useState("");
  const [newCompanionId,setNewCompanionId]=useState("");
  const [newEmergencyAccessCode,setNewEmergencyAccessCode]=useState("");
  const [newPassword,setNewPassword]=useState("");
  const [recoveryPrivateKey,setRecoveryPrivateKey]=useState<CryptoKey|null>(null);
  const [recoveryPollSecret,setRecoveryPollSecret]=useState<string>("");
  const [resetToken,setResetToken]=useState("");
  const [recovery,setRecovery]=useState<{message?:string;expiresAt:number}|null>(null);
  const [devices,setDevices]=useState<Device[]>([]);
  const [history,setHistory]=useState<any[]>([]);
  const [showSecurity,setShowSecurity]=useState(false);
  const [pairingPayload,setPairingPayload]=useState("");
  const [pairingBusy,setPairingBusy]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("");
  const token=()=>localStorage.getItem(TOKEN_KEY)??"";

  useEffect(()=>{let active=true;
    if(import.meta.env.PROD&&!API_BASE_URL){setError(`${API_BASE_URL_ERROR} Your saved session has been preserved.`);return;}
    const saved=token();if(!saved)return;
    request<Session>("/api/v1/auth/me","GET",undefined,saved).then(v=>{if(active)setSession(v)}).catch((failure:unknown)=>{
      const rejected=failure instanceof AuthRequestError&&(failure.status===401||failure.status===403);
      if(rejected)localStorage.removeItem(TOKEN_KEY);
      if(active)setError(rejected?"Your saved session expired or was revoked. Sign in again.":"Unable to validate your saved session because the API is temporarily unavailable. Your token has been preserved; retry when the service is reachable.");
    });
    return()=>{active=false};
  },[]);
  async function submit(e:FormEvent){e.preventDefault();setBusy(true);setError("");setNotice("");
    try{
      if(mode==="signup"){
        if(password.length<5)throw new Error("Use a password with at least 5 characters.");
        if(password!==confirmPassword)throw new Error("The passwords do not match.");
        const result=await request<IdentityResponse>("/api/v1/identity/register","POST",{name:name.trim(),phone_number:phone.trim(),date_of_birth:dateOfBirth,password});
        localStorage.setItem(TOKEN_KEY,result.access_token);setSession({user_id:result.user_id,handle:result.companion_id,display_name:result.display_name});
        setNewCompanionId(result.companion_id);setNewEmergencyAccessCode([result.recovery_code??"",result.emergency_access_code??""].join("\\n"));setPassword("");setConfirmPassword("");
      }else if(mode==="login"){
        const result=await request<IdentityResponse>("/api/v1/identity/login","POST",{companion_id:companionId.trim(),password});
        localStorage.setItem(TOKEN_KEY,result.access_token);setSession({user_id:result.user_id,handle:result.companion_id,display_name:result.display_name});setPassword("");
      }else if(mode==="code"){
        const result=await request<{recovery_code:string;emergency_access_code:string}>("/api/v1/identity/recovery/code/reset","POST",{companion_id:companionId.trim(),recovery_code:recoveryCode.trim(),new_password:newPassword});
        setPassword("");setNewPassword("");setRecoveryCode("");
        setNotice("Password reset complete. Save your new Recovery Code and Emergency Access Code: "+result.recovery_code+" | "+result.emergency_access_code);
        setMode("login");
      }else{
        const keyPair=await crypto.subtle.generateKey({name:"RSA-OAEP",modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:"SHA-256"},false,["encrypt","decrypt"]) as CryptoKeyPair;
        const spki=await crypto.subtle.exportKey("spki",keyPair.publicKey);
        const publicKeyB64=btoa(String.fromCharCode(...new Uint8Array(spki)));
        const pollSecretBytes=crypto.getRandomValues(new Uint8Array(32));
        const pollSecret=btoa(String.fromCharCode(...pollSecretBytes)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/g,"");
        const result=mode==="recover"
          ? await request<any>("/api/v1/identity/recovery","POST",{companion_id:companionId.trim(),browser_public_key:publicKeyB64,browser_poll_secret:pollSecret})
          : await request<any>("/api/v1/identity/emergency-recovery","POST",{companion_id:companionId.trim(),emergency_access_code:emergencyAccessCode.trim()||undefined,statement:recoveryStatement.trim(),browser_public_key:publicKeyB64,browser_poll_secret:pollSecret});
        setRecoveryResultPath(mode==="recover"?"/api/v1/identity/recovery/result":"/api/v1/identity/emergency-recovery/result");
        setRecoveryPrivateKey(keyPair.privateKey);setRecoveryPollSecret(pollSecret);setResetToken("");
        setRecovery({message:result.message,expiresAt:Date.now()+(result.expires_in??180)*1000});
        setNotice("Recovery request created. Keep this browser tab open while your trusted device approves it.");
      }
    }catch(err){setError(err instanceof Error?err.message:"Request failed");}finally{setBusy(false);}
  }
  useEffect(()=>{
    if(!recovery||!recoveryPrivateKey||resetToken)return;
    let active=true;
    const poll=async()=>{try{
      const result=await request<{algorithm:string;ciphertext:string}>(recoveryResultPath,"POST",{browser_poll_secret:recoveryPollSecret});
      if(!active)return;
      const cipher=Uint8Array.from(atob(result.ciphertext),c=>c.charCodeAt(0));
      const plain=await crypto.subtle.decrypt({name:"RSA-OAEP",label:new TextEncoder().encode("companion-os-password-reset-v1")},recoveryPrivateKey,cipher);
      if(active){setResetToken(new TextDecoder().decode(plain));setNotice("Trusted device approved. Choose a new password to finish recovery.");}
    }catch{/* Pending or expired challenge: the UI remains safe and can be restarted. */}};
    const timer=window.setInterval(()=>void poll(),1800);void poll();
    const expiry=window.setTimeout(()=>{if(active&&!resetToken){setRecovery(null);setRecoveryPrivateKey(null);setRecoveryPollSecret("");setNotice("The recovery request window expired. If the account is eligible, try again.");}},Math.max(0,recovery.expiresAt-Date.now()));
    return()=>{active=false;window.clearInterval(timer);window.clearTimeout(expiry);};
  },[recovery?.expiresAt,recoveryPrivateKey,recoveryPollSecret,recoveryResultPath,resetToken]);
  async function finishPasswordReset(){
    if(newPassword.length<5){setError("Use a password with at least 5 characters.");return;}
    setBusy(true);setError("");
    try{const resetResult=await request<{emergency_access_code:string}>("/api/v1/identity/password/reset","POST",{reset_token:resetToken,new_password:newPassword});setRecovery(null);setRecoveryPrivateKey(null);setRecoveryPollSecret("");setResetToken("");setNewPassword("");setNotice("Password reset complete. Sign in with your new password. Save your new Recovery Code: "+resetResult.recovery_code+" and Emergency Access Code: "+resetResult.emergency_access_code);setMode("login");}
    catch(e){setError(e instanceof Error?e.message:"Password reset failed.");}finally{setBusy(false);}
  }
  async function createPairingPayload(){
    if(!session)return;
    setPairingBusy(true);setError("");setPairingPayload("");
    try{
      const result=await request<any>("/api/v1/identity/pairing","POST",{name:"Android device"},token());
      setPairingPayload(JSON.stringify({pairing_token:result.pairing_token,challenge_id:result.challenge_id,owner_id:session.user_id,device_name:"Android device"},null,2));
      setNotice("One-time pairing payload created. It expires in three minutes; keep it private.");
    }catch(e){setError(e instanceof Error?e.message:"Could not create pairing payload");}
    finally{setPairingBusy(false);}
  }
  async function loadSecurity(){setError("");try{const [d,h]=await Promise.all([request<{devices:Device[]}>("/api/v1/identity/devices","GET",undefined,token()),request<{events:any[]}>("/api/v1/identity/recovery/history","GET",undefined,token())]);setDevices(d.devices);setHistory(h.events);setShowSecurity(true);}catch(e){setError(e instanceof Error?e.message:"Could not load security settings");}}
  async function rename(deviceId:string){const value=window.prompt("New trusted-device name");if(!value?.trim())return;try{await request("/api/v1/identity/devices/"+encodeURIComponent(deviceId),"PATCH",{name:value.trim()},token());await loadSecurity();}catch(e){setError(e instanceof Error?e.message:"Rename failed");}}
  async function revoke(deviceId:string){if(!window.confirm("Revoke this trusted device? It will no longer approve recovery."))return;try{await request("/api/v1/identity/devices/"+encodeURIComponent(deviceId),"DELETE",undefined,token());await loadSecurity();}catch(e){setError(e instanceof Error?e.message:"Revoke failed");}}
  async function logout(){try{await request("/api/v1/auth/logout","POST",{},token());}catch{/* session is cleared locally regardless */}localStorage.removeItem(TOKEN_KEY);setSession(null);setShowSecurity(false);}
  if(AUTH_BYPASS)return <>{children}</>;
  if(session)return <>{children}<div style={{position:"fixed",right:18,bottom:18,zIndex:9999,display:"flex",gap:8}}><button className="auth-action" onClick={loadSecurity}>Security</button><button className="auth-action" onClick={logout}>↪ Sign out</button></div>{newCompanionId&&<div role="dialog" aria-modal="true" aria-labelledby="created-id-title" style={{position:"fixed",inset:0,zIndex:11000,background:"#080710eF",display:"grid",placeItems:"center",padding:16}}><section className="auth-card" style={{width:"min(100%,480px)"}}><div className="auth-kicker">ACCOUNT CREATED</div><h1 id="created-id-title">Your Companion ID</h1><p className="auth-sub">Your account is ready. Save this ID somewhere secure. You will use it together with the password you just created every time you sign in.</p><div className="auth-success" style={{fontSize:20,fontWeight:800,textAlign:"center",letterSpacing:".08em",padding:18,margin:"18px 0"}}>{newCompanionId}</div><h3>Recovery Code — save it now</h3><p className="auth-note">Single-use password recovery credential. Keep it private.</p><div className="auth-success" style={{fontSize:15,fontWeight:800,textAlign:"center",padding:16,margin:"10px 0",whiteSpace:"pre-line"}}>{newEmergencyAccessCode.split("\\n")[0]}</div><h3>Emergency Access Code — save it now</h3><p className="auth-note">This code is shown only once. Store it securely; it is separate from your password and is not your date of birth.</p><div className="auth-success" style={{fontSize:15,fontWeight:800,textAlign:"center",padding:16,margin:"10px 0"}}>{newEmergencyAccessCode.split("\\n")[1]||"Code generation unavailable — contact support before signing out."}</div><button className="auth-action" type="button" onClick={()=>void navigator.clipboard?.writeText(newEmergencyAccessCode.split("\\n")[1]??"")}>Copy Emergency Access Code</button><button className="auth-submit" type="button" onClick={()=>void navigator.clipboard?.writeText(newCompanionId)}>Copy Companion ID</button><button className="auth-action" type="button" style={{width:"100%",marginTop:10}} onClick={()=>{setNewCompanionId("");setNewEmergencyAccessCode("");}}>Continue to Companion OS →</button><p className="auth-foot">Your password is not displayed or stored by this screen. Keep both credentials private. If you lose your ID, contact support; never share your password.</p></section></div>}{showSecurity&&<div style={{position:"fixed",inset:0,zIndex:10000,background:"#080710dd",display:"grid",placeItems:"center",padding:16}}><section className="auth-card" style={{maxHeight:"85vh",overflow:"auto"}}><button className="auth-link" onClick={()=>setShowSecurity(false)}>← Close</button><h1>Companion Security</h1><h3>Pair Android device</h3><p className="auth-note">Create a short-lived one-time pairing payload. Paste it into the Android app. The Android private key remains in Android Keystore.</p><button className="auth-submit" disabled={pairingBusy} onClick={createPairingPayload}>{pairingBusy?"Creating…":"Generate pairing payload"}</button>{pairingPayload&&<><div style={{display:"grid",placeItems:"center",gap:10,marginTop:14,padding:16,borderRadius:14,background:"#fff"}}><QRCodeSVG value={pairingPayload} size={220} level="M" includeMargin title="Short-lived trusted-device pairing QR code"/></div><p className="auth-note">Scan this QR from the Android app, or paste the JSON below. It contains a one-time pairing secret and expires in three minutes.</p><textarea readOnly value={pairingPayload} rows={7} style={{width:"100%",boxSizing:"border-box",marginTop:10,background:"#15151f",color:"#fff",borderRadius:10,padding:10}}/><button className="auth-action" onClick={()=>void navigator.clipboard.writeText(pairingPayload)}>Copy pairing payload</button></>}<h3>Trusted devices</h3>{devices.length?devices.map(d=><div key={d.device_id} className="auth-note" style={{marginBottom:8}}><strong>{d.name}</strong> · {d.status}<div style={{fontSize:10}}>Last used: {d.last_used_at??"Never"}</div><button className="auth-link" onClick={()=>rename(d.device_id)}>Rename</button>{" · "}<button className="auth-link" onClick={()=>revoke(d.device_id)}>Revoke</button></div>):<p className="auth-note">No trusted devices registered.</p>}<h3>Recovery history</h3>{history.length?history.map((h,i)=><div className="auth-note" key={h.challenge_id??i} style={{marginBottom:6}}>{h.status} · {new Date(h.created_at).toLocaleString()}</div>):<p className="auth-note">No recovery events.</p>}<p className="auth-foot">Android pairing requires the short-lived payload and a local biometric/device-credential approval. Recovery approvals are signed on the trusted device.</p></section></div>}</>;
  return <div className="auth-root"><style>{styles}</style><main className="auth-card"><div className="auth-brand"><div className="auth-mark">✧</div><div><strong>companion.</strong><small>PERSONAL OPERATING SYSTEM</small></div></div><div style={{color:"#a9d9ce",fontSize:10,fontWeight:700,letterSpacing:".2em"}}>YOUR SPACE. YOUR PROGRESS.</div><h1>{mode==="login"?"Welcome back.":mode==="signup"?"Create your account.":mode==="emergency"?"Emergency account recovery.":mode==="code"?"Recover with your Recovery Code.":"Recover your password."}</h1><p className="auth-sub">{mode==="login"?"Sign in using your Companion ID and password.":mode==="signup"?"Your Companion ID and recovery credentials are generated automatically.":"Request trusted-device approval, use a single-use Recovery Code, or submit an emergency ownership-review case."}</p>
  <div className="auth-tabs"><button aria-selected={mode==="login"} onClick={()=>{setMode("login");setError("");setNotice("");}}>Sign in</button><button aria-selected={mode==="signup"} onClick={()=>{setMode("signup");setError("");setNotice("");}}>Create account</button></div>
  <form className="auth-form" onSubmit={submit}>{mode==="signup"&&<><div className="auth-field"><label htmlFor="auth-name">Full name</label><input id="auth-name" autoComplete="name" required maxLength={120} value={name} onChange={e=>setName(e.target.value)} placeholder="Your name"/></div><div className="auth-field"><label htmlFor="auth-phone">Phone number</label><input id="auth-phone" autoComplete="tel" required minLength={7} maxLength={24} value={phone} onChange={e=>setPhone(e.target.value)} placeholder="+91…"/></div><div className="auth-field"><label htmlFor="auth-dob">Date of birth (private account attribute)</label><input id="auth-dob" type="date" autoComplete="bday" required value={dateOfBirth} onChange={e=>setDateOfBirth(e.target.value)}/><small className="auth-note">Your date of birth is not shown in recovery screens or reviewer case details.</small></div></>}
  {(mode==="login"||mode==="recover"||mode==="emergency"||mode==="code")&&<div className="auth-field"><label htmlFor="auth-id">Companion ID</label><input id="auth-id" autoComplete="username" required value={companionId} onChange={e=>setCompanionId(e.target.value)} placeholder="COS-XXXXXXXXXXXX"/></div>}
  {(mode==="login"||mode==="signup")&&<div className="auth-field"><label htmlFor="auth-password">Password</label><input id="auth-password" type="password" autoComplete={mode==="login"?"current-password":"new-password"} required minLength={mode==="signup"?5:1} maxLength={15} value={password} onChange={e=>setPassword(e.target.value)} placeholder={mode==="signup"?"5 to 15 characters":"Your password"}/></div>{mode==="signup"&&<div className="auth-field"><label htmlFor="auth-confirm-password">Confirm password</label><input id="auth-confirm-password" type="password" autoComplete="new-password" required minLength={5} maxLength={15} value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)} placeholder="Enter the same password again (5 to 15 characters)"/></div>}}
  {error&&<div className="auth-error" role="alert">{error}</div>}{notice&&<div className="auth-success" role="status">{notice}</div>}{recovery&&<div className="auth-note">Trusted-device recovery request submitted.<br/>{resetToken?"Approval received securely in this browser.":"If the account is eligible, keep this tab open while a trusted device reviews the request."}</div>}
  {mode==="code"&&<><div className="auth-field"><label htmlFor="auth-recovery-code">Recovery Code</label><input id="auth-recovery-code" required autoComplete="off" value={recoveryCode} onChange={e=>setRecoveryCode(e.target.value)} placeholder="COS-RC-…"/></div><div className="auth-field"><label htmlFor="auth-code-new-password">New password</label><input id="auth-code-new-password" type="password" required minLength={5} maxLength={15} value={newPassword} onChange={e=>setNewPassword(e.target.value)} placeholder="5 to 15 characters"/></div></>}{mode==="emergency"&&<><div className="auth-field"><label htmlFor="auth-eac">Emergency Access Code (optional)</label><input id="auth-eac" autoComplete="off" value={emergencyAccessCode} onChange={e=>setEmergencyAccessCode(e.target.value)} placeholder="EAC-…"/></div><div className="auth-field"><label htmlFor="auth-recovery-statement">Explain why you need account recovery and provide ownership evidence</label><textarea id="auth-recovery-statement" required minLength={40} maxLength={2000} value={recoveryStatement} onChange={e=>setRecoveryStatement(e.target.value)} rows={5} placeholder="Describe account history or other evidence that a reviewer can independently verify."/></div></>}{mode==="emergency"&&resetToken&&<div className="auth-note">Reviewer approval received. Choose a new password below.</div>}{(mode==="recover"||mode==="emergency")&&resetToken&&<div className="auth-field"><label htmlFor="auth-new-password">New password</label><input id="auth-new-password" type="password" autoComplete="new-password" minLength={5} maxLength={15} required value={newPassword} onChange={e=>setNewPassword(e.target.value)} placeholder="5 to 15 characters"/><button type="button" className="auth-submit" disabled={busy||newPassword.length<5} onClick={finishPasswordReset}>Set new password →</button></div>}
  <button className="auth-submit" disabled={busy}>{busy?"Please wait…":mode==="login"?"Sign in securely →":mode==="signup"?"Create my account →":mode==="recover"?"Request trusted-device recovery →":mode==="code"?"Reset password with Recovery Code →":"Submit emergency recovery case →"}</button></form>
  <div className="auth-foot">{mode==="login"?<>Forgot password? <button className="auth-link" onClick={()=>{setMode("recover");setError("");setNotice("");}}>Recover with trusted device</button><br/><button className="auth-link" onClick={()=>{setMode("code");setError("");setNotice("");}}>Use Recovery Code</button><br/><button className="auth-link" onClick={()=>{setMode("emergency");setError("");setNotice("");}}>Emergency account recovery</button></>:<button className="auth-link" onClick={()=>{setMode("login");setError("");setNotice("");}}>Back to sign in</button>}<br/>Phone numbers are not treated as verified identity proof. Passwords are never stored in this browser.</div></main></div>;
}
