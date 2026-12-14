"""Companion ID/password authentication and cryptographic trusted-device recovery."""
import base64, hashlib, hmac, secrets, uuid
from datetime import date, datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from app.db import get_db
from app.models import UserIdentity, AccountCredential, TrustedDevice, DevicePairingChallenge, PasswordRecoveryChallenge, PasswordResetGrant, EmergencyRecoveryCase
from app.security import issue_principal_token, require_local_access, consume_shared_rate_limit
from app.config import settings

router = APIRouter(prefix="/api/v1/identity", tags=["Identity & trusted devices"])
def now(): return datetime.now(timezone.utc)
def is_expired(value: datetime) -> bool:
    # SQLite drops tzinfo for DateTime(timezone=True); interpret stored naive
    # values as UTC so SQLite and PostgreSQL enforce identical expiry rules.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value <= now()
def digest(value: str) -> str: return hashlib.sha256(value.encode()).hexdigest()
def password_hash(password: str) -> str:
    salt=secrets.token_bytes(16)
    result=hashlib.scrypt(password.encode(),salt=salt,n=2**14,r=8,p=1,dklen=64)
    return "scrypt$16384$8$1$"+base64.urlsafe_b64encode(salt).decode()+"$"+base64.urlsafe_b64encode(result).decode()
def password_check(password: str, encoded: str) -> bool:
    try:
        algorithm,n,r,p,salt,expected=encoded.split("$")
        if algorithm!="scrypt" or (int(n),int(r),int(p))!=(16384,8,1): return False
        actual=hashlib.scrypt(password.encode(),salt=base64.urlsafe_b64decode(salt),n=int(n),r=int(r),p=int(p),dklen=64)
        return hmac.compare_digest(base64.urlsafe_b64encode(actual).decode(),expected)
    except (ValueError,TypeError): return False
def issue(identity):
    return {"user_id":identity.id,"companion_id":identity.handle.upper(),"display_name":identity.display_name,
            "access_token":issue_principal_token(identity.id,token_version=identity.token_version),
            "token_type":"bearer","expires_in":settings.principal_token_ttl_seconds}
def get_owner(db, principal):
    row=db.get(UserIdentity,principal["user_id"])
    if row is None or not row.is_active: raise HTTPException(401,"Account is unavailable")
    return row

class RegisterBody(BaseModel):
    name: str = Field(min_length=1,max_length=120)
    phone_number: str = Field(min_length=7,max_length=24)
    date_of_birth: date
    password: str = Field(min_length=5,max_length=15)
class LoginBody(BaseModel):
    companion_id: str = Field(min_length=8,max_length=40)
    password: str = Field(min_length=5,max_length=15)
class PairStartBody(BaseModel):
    name: str = Field(min_length=1,max_length=100)
class PairCompleteBody(BaseModel):
    pairing_token: str = Field(min_length=32,max_length=128)
    device_id: str = Field(min_length=8,max_length=64)
    device_name: str = Field(min_length=1,max_length=100)
    public_key: str = Field(min_length=80,max_length=2048)
    proof: str = Field(min_length=40,max_length=512)
class RecoveryStartBody(BaseModel):
    companion_id: str = Field(min_length=8,max_length=40)
    browser_public_key: str = Field(min_length=300,max_length=4096)
    browser_poll_secret: str = Field(min_length=43,max_length=128)
class RecoveryApproveBody(BaseModel):
    challenge_id: str
    device_id: str
    signature: str = Field(min_length=40,max_length=512)
class ResetBody(BaseModel):
    reset_token: str = Field(min_length=32,max_length=128)
    new_password: str = Field(min_length=5,max_length=15)
class RecoveryCodeResetBody(BaseModel):
    companion_id: str = Field(min_length=8, max_length=40)
    recovery_code: str = Field(min_length=20, max_length=120)
    new_password: str = Field(min_length=5, max_length=15)
class RenameBody(BaseModel):
    name: str = Field(min_length=1,max_length=100)

@router.post("/register",status_code=201)
def register(body:RegisterBody,request:Request,db:Session=Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not consume_shared_rate_limit("identity-register-ip:"+digest(ip), 5, 3600):
        raise HTTPException(429,"Too many account creation attempts. Try again later.")
    # Phone is a contact attribute, not verified identity proof.
    companion_id="COS-"+secrets.token_hex(6).upper()
    identity=UserIdentity(id=secrets.token_urlsafe(24),handle=companion_id.casefold(),display_name=body.name.strip(),is_active=True)
    db.add(identity); db.flush()
    emergency_code = "EAC-" + secrets.token_urlsafe(24)
    recovery_code = "COS-RC-" + secrets.token_urlsafe(24)
    dob_digest = hmac.new(settings.principal_token_secret.encode(), b"companion-dob-v1|" + body.date_of_birth.isoformat().encode(), hashlib.sha256).hexdigest()
    db.add(AccountCredential(owner_id=identity.id,password_hash=password_hash(body.password),phone_number=body.phone_number.strip(),phone_verified=False,
                             date_of_birth_hash=dob_digest,emergency_access_code_hash=digest(emergency_code),recovery_code_hash=digest(recovery_code)))
    try: db.commit()
    except IntegrityError as exc: db.rollback(); raise HTTPException(409,"Could not allocate Companion ID; retry registration") from exc
    db.info["principal_id"]=identity.id
    try:
        from app.bootstrap import seed_personal_workspace
        seed_personal_workspace(db,identity.id)
    finally:
        db.info.pop("principal_id",None)
    response = issue(identity)
    response["emergency_access_code"] = emergency_code  # shown once; only its hash is persisted
    response["recovery_code"] = recovery_code  # separate single-use password recovery credential
    return response

@router.post("/login")
def login(body:LoginBody,request:Request,db:Session=Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    handle = body.companion_id.strip().casefold()
    if not consume_shared_rate_limit("identity-login-ip:"+digest(ip), 30, 300) or not consume_shared_rate_limit("identity-login-account:"+digest(ip+":"+handle), 8, 300):
        raise HTTPException(429,"Too many sign-in attempts. Try again later.")
    identity=db.scalar(select(UserIdentity).where(UserIdentity.handle==handle,UserIdentity.is_active.is_(True)))
    credential=db.get(AccountCredential,identity.id) if identity else None
    if credential is None or not password_check(body.password,credential.password_hash):
        raise HTTPException(401,"Invalid Companion ID or password")
    return issue(identity)

@router.post("/pairing")
def pairing_start(body:PairStartBody,request:Request,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal)
    ip = request.client.host if request.client else "unknown"
    if not consume_shared_rate_limit("identity-pairing:"+digest(owner.id+":"+ip), 10, 300):
        raise HTTPException(429,"Too many device-pairing attempts. Try again later.")
    token=secrets.token_urlsafe(32); row=DevicePairingChallenge(id=secrets.token_urlsafe(24),owner_id=owner.id,token_hash=digest(token),expires_at=now()+timedelta(minutes=3))
    db.add(row); db.commit()
    return {"pairing_token":token,"challenge_id":row.id,"expires_at":row.expires_at.isoformat(),"purpose":"companion-device-pairing","device_name":body.name}

@router.post("/pairing/complete",status_code=201)
def pairing_complete(body:PairCompleteBody,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal); row=db.scalar(select(DevicePairingChallenge).where(DevicePairingChallenge.token_hash==digest(body.pairing_token),DevicePairingChallenge.owner_id==owner.id).with_for_update())
    if row is None or row.consumed_at is not None or is_expired(row.expires_at): raise HTTPException(410,"Pairing challenge expired or already used")
    try:
        pub=serialization.load_der_public_key(base64.b64decode(body.public_key,validate=True))
        if not isinstance(pub,ec.EllipticCurvePublicKey) or not isinstance(pub.curve,ec.SECP256R1): raise ValueError()
        pub.verify(base64.b64decode(body.proof,validate=True),("companion-os-pair-v1|"+row.id+"|"+owner.id+"|"+body.device_id).encode(),ec.ECDSA(hashes.SHA256()))
    except Exception: raise HTTPException(400,"Device key proof is invalid")
    device=TrustedDevice(id=secrets.token_urlsafe(24),owner_id=owner.id,device_id=body.device_id,name=body.device_name.strip(),public_key=body.public_key,status="active")
    # Consume the challenge with a conditional write. SELECT FOR UPDATE is not
    # enforced by SQLite, so the state predicate is the cross-dialect replay guard.
    claimed = db.execute(update(DevicePairingChallenge.__table__).where(
        DevicePairingChallenge.id == row.id,
        DevicePairingChallenge.owner_id == owner.id,
        DevicePairingChallenge.consumed_at.is_(None),
        DevicePairingChallenge.expires_at > now(),
    ).values(consumed_at=now()).execution_options(synchronize_session=False))
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(410,"Pairing challenge expired or already used")
    db.add(device)
    try: db.commit()
    except IntegrityError as exc: db.rollback(); raise HTTPException(409,"This device is already registered") from exc
    return {"registered":True,"device_id":device.device_id,"trusted_device_id":device.id}

@router.get("/devices")
def list_devices(db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal)
    return {"devices":[{"device_id":d.device_id,"name":d.name,"status":d.status,"created_at":d.created_at.isoformat(),"last_used_at":d.last_used_at.isoformat() if d.last_used_at else None} for d in db.scalars(select(TrustedDevice).where(TrustedDevice.owner_id==owner.id).order_by(TrustedDevice.created_at.desc())).all()]}

@router.patch("/devices/{device_id}")
def rename_device(device_id:str,body:RenameBody,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal); d=db.scalar(select(TrustedDevice).where(TrustedDevice.owner_id==owner.id,TrustedDevice.device_id==device_id,TrustedDevice.status=="active"))
    if d is None: raise HTTPException(404,"Trusted device not found")
    d.name=body.name.strip(); db.commit(); return {"updated":True}

@router.delete("/devices/{device_id}")
def revoke_device(device_id:str,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal); d=db.scalar(select(TrustedDevice).where(TrustedDevice.owner_id==owner.id,TrustedDevice.device_id==device_id,TrustedDevice.status=="active"))
    if d is None: raise HTTPException(404,"Trusted device not found")
    d.status="revoked"; d.revoked_at=now(); db.commit(); return {"revoked":True}

@router.post("/recovery", status_code=202)
def recovery_start(body:RecoveryStartBody,request:Request,db:Session=Depends(get_db)):
    # Shared database limiter prevents inexpensive recovery enumeration.
    ip = request.client.host if request.client else "unknown"
    if not consume_shared_rate_limit("identity-recovery-ip:"+digest(ip), 5, 300):
        raise HTTPException(429, "Too many recovery attempts. Try again later.")
    # Validate the browser key independently of account eligibility so the
    # response does not reveal whether a Companion ID exists or has a device.
    try:
        browser_key = serialization.load_der_public_key(base64.b64decode(body.browser_public_key, validate=True))
        if not isinstance(browser_key, rsa.RSAPublicKey) or browser_key.key_size < 2048:
            raise ValueError("RSA-2048 or stronger key required")
    except Exception as exc:
        raise HTTPException(400, "Browser recovery key is invalid") from exc

    identity=db.scalar(select(UserIdentity).where(UserIdentity.handle==body.companion_id.strip().casefold(),UserIdentity.is_active.is_(True)))
    credential = db.get(AccountCredential, identity.id) if identity else None
    active = db.scalar(select(TrustedDevice.id).where(
        TrustedDevice.owner_id == identity.id, TrustedDevice.status == "active"
    ).limit(1)) if credential else None
    if identity is not None and credential is not None and active:
        challenge=PasswordRecoveryChallenge(
            id=secrets.token_urlsafe(24), owner_id=identity.id, nonce=secrets.token_urlsafe(32),
            browser_public_key=body.browser_public_key,
            browser_poll_secret_hash=digest(body.browser_poll_secret),
            expires_at=now()+timedelta(minutes=3),
        )
        db.add(challenge)
        db.commit()

    # Identical status and response for unknown, ineligible and eligible accounts.
    # The browser discovers approval only through possession of its poll secret.
    return {"accepted":True,"message":"If the account is eligible, a trusted-device request has been created.","expires_in":180}

class EmergencyRecoveryStartBody(BaseModel):
    companion_id: str = Field(min_length=8, max_length=40)
    emergency_access_code: str | None = Field(default=None, min_length=20, max_length=100)
    statement: str = Field(min_length=40, max_length=2000)
    browser_public_key: str = Field(min_length=300, max_length=4096)
    browser_poll_secret: str = Field(min_length=43, max_length=128)


class EmergencyRecoveryDecisionBody(BaseModel):
    case_id: str = Field(min_length=20, max_length=64)
    decision: str = Field(pattern="^(approve|reject)$")
    note: str = Field(min_length=10, max_length=500)


def _require_recovery_reviewer(token: str | None = Header(default=None, alias="X-Recovery-Admin-Token")):
    expected = settings.recovery_admin_token
    if len(expected) < 32 or token is None or not hmac.compare_digest(token, expected):
        raise HTTPException(403, "Emergency recovery reviewer authorization required")
    return True


@router.post("/emergency-recovery", status_code=202)
def emergency_recovery_start(body: EmergencyRecoveryStartBody, request: Request, db: Session = Depends(get_db)):
    """Create a private manual-review case; DOB is never requested, returned or logged."""
    ip = request.client.host if request.client else "unknown"
    if not consume_shared_rate_limit("identity-emergency-recovery:" + digest(ip), 3, 86400):
        raise HTTPException(429, "Too many emergency recovery requests. Try again later.")
    try:
        browser_key = serialization.load_der_public_key(base64.b64decode(body.browser_public_key, validate=True))
        if not isinstance(browser_key, rsa.RSAPublicKey) or browser_key.key_size < 2048:
            raise ValueError("RSA-2048 or stronger key required")
    except Exception as exc:
        raise HTTPException(400, "Browser recovery key is invalid") from exc

    identity = db.scalar(select(UserIdentity).where(
        UserIdentity.handle == body.companion_id.strip().casefold(), UserIdentity.is_active.is_(True)
    ))
    credential = db.get(AccountCredential, identity.id) if identity else None
    verified = bool(
        credential and body.emergency_access_code and credential.emergency_access_code_hash
        and hmac.compare_digest(credential.emergency_access_code_hash, digest(body.emergency_access_code))
    )
    # A case may still be submitted without the EAC: reviewers must then establish
    # ownership using independently verifiable evidence. Never disclose account eligibility.
    if identity and credential:
        case = EmergencyRecoveryCase(
            id=secrets.token_urlsafe(24), owner_id=identity.id, statement=body.statement.strip(),
            emergency_code_verified=verified, browser_public_key=body.browser_public_key,
            browser_poll_secret_hash=digest(body.browser_poll_secret),
            expires_at=now() + timedelta(days=2), status="pending",
        )
        db.add(case)
        db.commit()
    return {"accepted": True, "message": "If the account is eligible, an emergency recovery case has been submitted.", "expires_in": 172800}


@router.get("/emergency-recovery/reviewer/cases")
def emergency_recovery_review_queue(db: Session = Depends(get_db), authorized: bool = Depends(_require_recovery_reviewer)):
    rows = db.scalars(select(EmergencyRecoveryCase).where(
        EmergencyRecoveryCase.status == "pending", EmergencyRecoveryCase.expires_at > now()
    ).order_by(EmergencyRecoveryCase.created_at.asc()).limit(100)).all()
    return {"cases": [{
        "case_id": row.id, "companion_id": db.get(UserIdentity, row.owner_id).handle.upper(),
        "statement": row.statement, "emergency_code_verified": row.emergency_code_verified,
        "created_at": row.created_at.isoformat(), "expires_at": row.expires_at.isoformat(),
    } for row in rows]}


@router.post("/emergency-recovery/reviewer/decision")
def emergency_recovery_decision(body: EmergencyRecoveryDecisionBody, db: Session = Depends(get_db),
                                authorized: bool = Depends(_require_recovery_reviewer),
                                reviewer: str | None = Header(default=None, alias="X-Recovery-Reviewer")):
    row = db.scalar(select(EmergencyRecoveryCase).where(
        EmergencyRecoveryCase.id == body.case_id, EmergencyRecoveryCase.status == "pending"
    ).with_for_update())
    if row is None or is_expired(row.expires_at):
        raise HTTPException(404, "Pending recovery case not found")
    row.reviewed_at = now()
    row.reviewer_id = (reviewer or "authorized-reviewer")[:120]
    row.decision_note = body.note.strip()
    if body.decision == "reject":
        row.status = "rejected"
        db.commit()
        return {"decision": "rejected"}
    owner = db.get(UserIdentity, row.owner_id)
    credential = db.get(AccountCredential, row.owner_id)
    if owner is None or credential is None:
        db.rollback()
        raise HTTPException(404, "Account is unavailable")
    raw = secrets.token_urlsafe(48)
    grant = PasswordResetGrant(id=secrets.token_urlsafe(24), owner_id=owner.id,
        token_hash=digest(raw), expires_at=now() + timedelta(minutes=15))
    public_key = serialization.load_der_public_key(base64.b64decode(row.browser_public_key, validate=True))
    ciphertext = base64.b64encode(public_key.encrypt(
        raw.encode(), padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(), label=b"companion-os-password-reset-v1")
    )).decode("ascii")
    row.status = "approved"
    row.encrypted_reset_authorization = ciphertext
    db.add(grant)
    db.commit()
    return {"decision": "approved", "handoff": "encrypted-for-requesting-browser", "expires_in": 900}


class EmergencyRecoveryResultBody(BaseModel):
    browser_poll_secret: str = Field(min_length=43, max_length=128)


@router.post("/emergency-recovery/result")
def emergency_recovery_result(body: EmergencyRecoveryResultBody, db: Session = Depends(get_db)):
    row = db.scalar(select(EmergencyRecoveryCase).where(
        EmergencyRecoveryCase.browser_poll_secret_hash == digest(body.browser_poll_secret)
    ).order_by(EmergencyRecoveryCase.created_at.desc()).limit(1).with_for_update())
    if row is None or row.status != "approved" or is_expired(row.expires_at) or not row.encrypted_reset_authorization or row.handoff_delivered_at is not None:
        raise HTTPException(404, "Emergency recovery result is unavailable")
    ciphertext = row.encrypted_reset_authorization
    claimed = db.execute(update(EmergencyRecoveryCase.__table__).where(
        EmergencyRecoveryCase.id == row.id, EmergencyRecoveryCase.status == "approved",
        EmergencyRecoveryCase.browser_poll_secret_hash == digest(body.browser_poll_secret),
        EmergencyRecoveryCase.handoff_delivered_at.is_(None), EmergencyRecoveryCase.expires_at > now(),
    ).values(handoff_delivered_at=now()).execution_options(synchronize_session=False))
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(404, "Emergency recovery result is unavailable")
    db.commit()
    return {"algorithm": "RSA-OAEP-256", "ciphertext": ciphertext, "expires_in": 900}


@router.get("/recovery/history")
def recovery_history(db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal)
    rows=db.scalars(select(PasswordRecoveryChallenge).where(PasswordRecoveryChallenge.owner_id==owner.id).order_by(PasswordRecoveryChallenge.created_at.desc()).limit(50)).all()
    return {"events":[{"challenge_id":r.id,"status":r.status,"created_at":r.created_at.isoformat(),"expires_at":r.expires_at.isoformat(),"approved_device_id":r.approved_device_id,"consumed":r.consumed_at is not None} for r in rows]}

@router.get("/recovery/pending")
def recovery_pending(db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal)
    rows=db.scalars(select(PasswordRecoveryChallenge).where(PasswordRecoveryChallenge.owner_id==owner.id,PasswordRecoveryChallenge.status=="pending",PasswordRecoveryChallenge.expires_at>now()).order_by(PasswordRecoveryChallenge.created_at.desc())).all()
    return {"challenges":[{"challenge_id":r.id,"nonce":r.nonce,"owner_id":r.owner_id,"expires_at":r.expires_at.isoformat(),"signature_payload":f"companion-os-recovery-v1|{r.id}|{r.owner_id}|{r.nonce}|{int(r.expires_at.timestamp())}"} for r in rows]}

@router.post("/recovery/approve")
def recovery_approve(body:RecoveryApproveBody,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    owner=get_owner(db,principal)
    challenge=db.scalar(select(PasswordRecoveryChallenge).where(PasswordRecoveryChallenge.id==body.challenge_id,PasswordRecoveryChallenge.owner_id==owner.id).with_for_update())
    device=db.scalar(select(TrustedDevice).where(TrustedDevice.owner_id==owner.id,TrustedDevice.device_id==body.device_id,TrustedDevice.status=="active"))
    if challenge is None or challenge.status!="pending" or is_expired(challenge.expires_at) or device is None: raise HTTPException(410,"Recovery challenge expired or device is not trusted")
    payload=f"companion-os-recovery-v1|{challenge.id}|{owner.id}|{challenge.nonce}|{int(challenge.expires_at.timestamp())}".encode()
    try:
        pub=serialization.load_der_public_key(base64.b64decode(device.public_key,validate=True))
        pub.verify(base64.b64decode(body.signature,validate=True),payload,ec.ECDSA(hashes.SHA256()))
    except Exception: raise HTTPException(400,"Trusted-device signature is invalid")
    raw=secrets.token_urlsafe(48)
    grant=PasswordResetGrant(id=secrets.token_urlsafe(24),owner_id=owner.id,token_hash=digest(raw),expires_at=now()+timedelta(minutes=5))
    browser_key = serialization.load_der_public_key(base64.b64decode(challenge.browser_public_key, validate=True))
    ciphertext = base64.b64encode(browser_key.encrypt(
        raw.encode(),
        padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=b"companion-os-password-reset-v1"),
    )).decode("ascii")
    # Atomically transition pending -> approved. This prevents concurrent replay
    # approvals from minting multiple valid reset grants on SQLite or PostgreSQL.
    claimed = db.execute(update(PasswordRecoveryChallenge.__table__).where(
        PasswordRecoveryChallenge.id == challenge.id,
        PasswordRecoveryChallenge.owner_id == owner.id,
        PasswordRecoveryChallenge.status == "pending",
        PasswordRecoveryChallenge.consumed_at.is_(None),
        PasswordRecoveryChallenge.expires_at > now(),
    ).values(status="approved", approved_device_id=device.device_id,
             consumed_at=now(), encrypted_reset_authorization=ciphertext).execution_options(synchronize_session=False))
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(410,"Recovery challenge has already been approved or expired")
    db.add(grant)
    device.last_used_at=now()
    db.commit()
    return {"approved":True,"handoff":"encrypted-for-requesting-browser","expires_in":300}

@router.post("/recovery/code/reset")
def reset_with_recovery_code(body: RecoveryCodeResetBody, request: Request, db: Session = Depends(get_db)):
    """Single-use offline recovery code resets the password without phone, email or device."""
    ip = request.client.host if request.client else "unknown"
    handle = body.companion_id.strip().casefold()
    if not consume_shared_rate_limit("identity-recovery-code-ip:" + digest(ip), 5, 300) or not consume_shared_rate_limit(
        "identity-recovery-code-account:" + digest(ip + ":" + handle), 5, 900
    ):
        raise HTTPException(429, "Too many recovery attempts. Try again later.")
    identity = db.scalar(select(UserIdentity).where(UserIdentity.handle == handle, UserIdentity.is_active.is_(True)))
    credential = db.get(AccountCredential, identity.id) if identity else None
    if credential is None or not credential.recovery_code_hash or not hmac.compare_digest(
        credential.recovery_code_hash, digest(body.recovery_code)
    ):
        raise HTTPException(401, "Invalid Companion ID or recovery code")
    old_hash = credential.recovery_code_hash
    consumed = db.execute(update(AccountCredential).where(
        AccountCredential.owner_id == identity.id,
        AccountCredential.recovery_code_hash == old_hash,
    ).values(recovery_code_hash=None).execution_options(synchronize_session=False))
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(410, "Recovery code has already been used")
    new_recovery_code = "COS-RC-" + secrets.token_urlsafe(24)
    new_emergency_code = "EAC-" + secrets.token_urlsafe(24)
    credential = db.get(AccountCredential, identity.id)
    credential.password_hash = password_hash(body.new_password)
    credential.recovery_code_hash = digest(new_recovery_code)
    credential.emergency_access_code_hash = digest(new_emergency_code)
    identity.token_version += 1
    db.execute(update(PasswordResetGrant.__table__).where(
        PasswordResetGrant.owner_id == identity.id,
        PasswordResetGrant.consumed_at.is_(None),
    ).values(consumed_at=now()).execution_options(synchronize_session=False))
    db.commit()
    return {"password_reset": True, "sessions_revoked": True,
            "recovery_code": new_recovery_code, "emergency_access_code": new_emergency_code}


@router.post("/password/reset")
def reset_password(body:ResetBody,db:Session=Depends(get_db)):
    grant=db.scalar(select(PasswordResetGrant).where(PasswordResetGrant.token_hash==digest(body.reset_token)))
    if grant is None or grant.consumed_at is not None or is_expired(grant.expires_at):
        raise HTTPException(410,"Reset authorization expired or already used")
    # Claim the one-time grant using a conditional UPDATE; row locks alone do
    # not protect this transition on SQLite.
    claimed = db.execute(update(PasswordResetGrant.__table__).where(
        PasswordResetGrant.id == grant.id,
        PasswordResetGrant.consumed_at.is_(None),
        PasswordResetGrant.expires_at > now(),
    ).values(consumed_at=now()).execution_options(synchronize_session=False))
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(410,"Reset authorization expired or already used")
    identity=db.scalar(select(UserIdentity).where(UserIdentity.id==grant.owner_id).with_for_update())
    credential=db.get(AccountCredential,grant.owner_id)
    if credential is None or identity is None:
        db.rollback()
        raise HTTPException(404,"Account credential not found")
    credential.password_hash=password_hash(body.new_password)
    # Rotate the Emergency Access Code after every successful password reset.
    new_emergency_code = "EAC-" + secrets.token_urlsafe(24)
    new_recovery_code = "COS-RC-" + secrets.token_urlsafe(24)
    credential.emergency_access_code_hash = digest(new_emergency_code)
    credential.recovery_code_hash = digest(new_recovery_code)
    identity.token_version+=1
    # A successful reset invalidates any other outstanding reset grants for
    # this account, not only the grant used in this request.
    db.execute(update(PasswordResetGrant.__table__).where(
        PasswordResetGrant.owner_id == grant.owner_id,
        PasswordResetGrant.id != grant.id,
        PasswordResetGrant.consumed_at.is_(None),
    ).values(consumed_at=now()).execution_options(synchronize_session=False))
    db.commit()
    return {"password_reset":True,"sessions_revoked":True,"emergency_access_code":new_emergency_code,"recovery_code":new_recovery_code}


class RecoveryResultBody(BaseModel):
    browser_poll_secret: str = Field(min_length=43, max_length=128)


@router.post("/recovery/result")
def recovery_result(body: RecoveryResultBody, db: Session = Depends(get_db)):
    """Proof-of-possession gated, single-use ciphertext delivery to the initiating browser."""
    challenge = db.scalar(select(PasswordRecoveryChallenge).where(
        PasswordRecoveryChallenge.browser_poll_secret_hash == digest(body.browser_poll_secret)
    ).order_by(PasswordRecoveryChallenge.created_at.desc()).limit(1).with_for_update())
    if challenge is None or not challenge.browser_poll_secret_hash or not hmac.compare_digest(
        challenge.browser_poll_secret_hash, digest(body.browser_poll_secret)
    ):
        raise HTTPException(404, "Recovery result is unavailable")
    if challenge.status != "approved" or is_expired(challenge.expires_at) or not challenge.encrypted_reset_authorization or challenge.handoff_delivered_at is not None:
        raise HTTPException(404, "Recovery result is unavailable")
    ciphertext = challenge.encrypted_reset_authorization
    # Atomic single-use handoff: concurrent browser polls cannot both receive
    # the encrypted reset authorization, even where SELECT FOR UPDATE is a no-op.
    claimed = db.execute(update(PasswordRecoveryChallenge.__table__).where(
        PasswordRecoveryChallenge.id == challenge.id,
        PasswordRecoveryChallenge.browser_poll_secret_hash == digest(body.browser_poll_secret),
        PasswordRecoveryChallenge.status == "approved",
        PasswordRecoveryChallenge.expires_at > now(),
        PasswordRecoveryChallenge.encrypted_reset_authorization.is_not(None),
        PasswordRecoveryChallenge.handoff_delivered_at.is_(None),
    ).values(handoff_delivered_at=now()).execution_options(synchronize_session=False))
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(404, "Recovery result is unavailable")
    db.commit()
    return {"algorithm":"RSA-OAEP-256","ciphertext":ciphertext,"expires_in":300}
