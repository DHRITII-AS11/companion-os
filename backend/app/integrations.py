"""Credential-gated GitHub OAuth and Razorpay payment adapters."""
from __future__ import annotations
import base64, hashlib, hmac, secrets
from datetime import datetime, timezone
from urllib.parse import urlencode, quote
from cryptography.fernet import Fernet, InvalidToken
import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Resource


def _fernet() -> Fernet:
    if not settings.token_encryption_key:
        raise HTTPException(503, "TOKEN_ENCRYPTION_KEY is not configured.")
    try: return Fernet(settings.token_encryption_key.encode())
    except Exception: raise HTTPException(503, "TOKEN_ENCRYPTION_KEY must be a valid Fernet key.")


def encrypt_token(token: str) -> str:
    return _fernet().encrypt(token.encode()).decode()


def decrypt_token(ciphertext: str) -> str:
    try: return _fernet().decrypt(ciphertext.encode()).decode()
    except (InvalidToken, ValueError): raise HTTPException(500, "Stored integration credential cannot be decrypted.")


def oauth_state_hash(state: str) -> str:
    return hashlib.sha256(state.encode()).hexdigest()


def create_github_authorization(db: Session) -> dict:
    if not settings.github_client_id or not settings.github_client_secret or not settings.oauth_state_secret:
        raise HTTPException(503, "GitHub OAuth client and OAUTH_STATE_SECRET must be configured.")
    nonce = secrets.token_urlsafe(32)
    signature = hmac.new(settings.oauth_state_secret.encode(), nonce.encode(), hashlib.sha256).hexdigest()
    state = nonce + "." + signature
    db.add(Resource(resource_type="oauth_state", title="github-oauth-state", status="pending",
                    payload={"state_hash": oauth_state_hash(state), "expires_at": datetime.now(timezone.utc).timestamp() + 600, "used": False}))
    db.commit()
    params = {"client_id": settings.github_client_id, "redirect_uri": settings.github_redirect_uri,
              "scope": "read:user user:email repo", "state": state}
    return {"authorization_url": "https://github.com/login/oauth/authorize?" + urlencode(params), "expires_in": 600}


def complete_github_authorization(db: Session, code: str, state: str) -> dict:
    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(503, "GitHub OAuth credentials are not configured.")
    if not settings.oauth_state_secret or "." not in state:
        raise HTTPException(400, "OAuth state signature is invalid.")
    nonce, supplied_signature = state.rsplit(".", 1)
    expected_signature = hmac.new(settings.oauth_state_secret.encode(), nonce.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_signature, supplied_signature):
        raise HTTPException(400, "OAuth state signature is invalid.")
    state_hash = oauth_state_hash(state)
    candidates = db.scalars(select(Resource).where(Resource.resource_type == "oauth_state", Resource.title == "github-oauth-state", Resource.status == "pending")).all()
    record = next((row for row in candidates if hmac.compare_digest(row.payload.get("state_hash", ""), state_hash)), None)
    if not record or record.payload.get("used") or record.payload.get("expires_at", 0) < datetime.now(timezone.utc).timestamp():
        raise HTTPException(400, "OAuth state is invalid, expired or already used.")
    principal_id = record.owner_id
    if not principal_id:
        raise HTTPException(400, "OAuth state is not bound to a principal.")
    from app.models import UserIdentity
    identity = db.get(UserIdentity, principal_id)
    if not identity or not identity.is_active:
        raise HTTPException(401, "OAuth principal is inactive or unknown.")
    db.info["principal_id"] = principal_id
    record.status = "consumed"; record.payload = {**record.payload, "used": True}; db.commit()
    try:
        token_response = httpx.post("https://github.com/login/oauth/access_token",
            data={"client_id": settings.github_client_id, "client_secret": settings.github_client_secret, "code": code, "redirect_uri": settings.github_redirect_uri},
            headers={"Accept": "application/json"}, timeout=15)
        token_response.raise_for_status(); token_data = token_response.json()
        access_token = token_data.get("access_token")
        if not access_token: raise HTTPException(502, "GitHub did not return an access token.")
        profile_response = httpx.get("https://api.github.com/user", headers={"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"}, timeout=15)
        profile_response.raise_for_status(); profile = profile_response.json()
        encrypted = encrypt_token(access_token)
    except HTTPException: raise
    except httpx.HTTPError as exc: raise HTTPException(502, f"GitHub OAuth exchange failed: {type(exc).__name__}")
    secrets_rows = db.scalars(select(Resource).where(Resource.resource_type == "integration_secret", Resource.title == "github-token")).all()
    if secrets_rows:
        row = secrets_rows[0]; row.payload = {"ciphertext": encrypted, "account": profile.get("login"), "scopes": token_data.get("scope", "").split(","), "token_type": token_data.get("token_type", "bearer")}
    else:
        db.add(Resource(resource_type="integration_secret", title="github-token", status="connected", payload={"ciphertext": encrypted, "account": profile.get("login"), "scopes": token_data.get("scope", "").split(","), "token_type": token_data.get("token_type", "bearer")}))
    db.commit()
    return {"connected": True, "account": profile.get("login"), "scopes": token_data.get("scope", "").split(",")}


def github_access_token(db: Session) -> str:
    row = db.scalar(select(Resource).where(Resource.resource_type == "integration_secret", Resource.title == "github-token", Resource.status == "connected"))
    if not row: raise HTTPException(409, "GitHub is not connected. Complete OAuth first.")
    return decrypt_token(row.payload["ciphertext"])


def publish_github_file(db: Session, owner: str, repository: str, path: str, content: str, commit_message: str = "Update Companion OS learning journey") -> dict:
    token = github_access_token(db)
    if path.startswith("/") or ".." in path.split("/"):
        raise HTTPException(422, "Repository path is invalid.")
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    encoded_path = quote(path, safe="/")
    url = f"https://api.github.com/repos/{owner}/{repository}/contents/{encoded_path}"
    try:
        current = httpx.get(url, headers=headers, timeout=15)
        sha = current.json().get("sha") if current.status_code == 200 else None
        body = {"message": commit_message[:200], "content": base64.b64encode(content.encode()).decode()}
        if sha: body["sha"] = sha
        response = httpx.put(url, headers=headers, json=body, timeout=20); response.raise_for_status()
        result = response.json()
        return {"published": True, "html_url": result.get("content", {}).get("html_url"), "commit": result.get("commit", {}).get("sha")}
    except httpx.HTTPError as exc: raise HTTPException(502, f"GitHub repository publish failed: {type(exc).__name__}")


def create_razorpay_order(amount_inr: int, description: str) -> dict:
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(503, "Razorpay credentials are not configured.")
    try:
        response = httpx.post("https://api.razorpay.com/v1/orders", auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            json={"amount": amount_inr * 100, "currency": "INR", "receipt": "companion_" + secrets.token_hex(8), "notes": {"description": description[:240]}}, timeout=15)
        response.raise_for_status(); order = response.json()
        return {"id": order["id"], "amount": order["amount"], "currency": order["currency"], "status": order["status"], "key_id": settings.razorpay_key_id}
    except httpx.HTTPError as exc: raise HTTPException(502, f"Razorpay order creation failed: {type(exc).__name__}")


def create_razorpay_subscription(plan_id: str, total_count: int, quantity: int, customer_notify: bool) -> dict:
    """Create a subscription against a plan configured in the Razorpay merchant dashboard."""
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(503, "Razorpay credentials are not configured.")
    try:
        response = httpx.post("https://api.razorpay.com/v1/subscriptions",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            json={"plan_id": plan_id, "total_count": total_count, "quantity": quantity,
                  "customer_notify": customer_notify}, timeout=15)
        response.raise_for_status(); subscription = response.json()
        return {"id": subscription["id"], "status": subscription.get("status", "created"),
                "short_url": subscription.get("short_url"), "plan_id": subscription.get("plan_id"),
                "total_count": subscription.get("total_count"), "key_id": settings.razorpay_key_id}
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"Razorpay subscription creation failed: {type(exc).__name__}")
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(502, "Razorpay returned an invalid subscription response.") from exc


def cancel_razorpay_subscription(subscription_id: str, cancel_at_cycle_end: bool) -> dict:
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(503, "Razorpay credentials are not configured.")
    if not subscription_id.startswith("sub_") or len(subscription_id) > 128:
        raise HTTPException(422, "Invalid Razorpay subscription ID.")
    try:
        response = httpx.post(f"https://api.razorpay.com/v1/subscriptions/{quote(subscription_id, safe='')}/cancel",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            json={"cancel_at_cycle_end": cancel_at_cycle_end}, timeout=15)
        response.raise_for_status(); result = response.json()
        return {"id": result.get("id", subscription_id), "status": result.get("status", "cancelled"),
                "cancel_at_cycle_end": cancel_at_cycle_end}
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"Razorpay subscription cancellation failed: {type(exc).__name__}")


def verify_razorpay_signature(order_id: str, payment_id: str, signature: str) -> bool:
    if not settings.razorpay_key_secret: raise HTTPException(503, "Razorpay credentials are not configured.")
    expected = hmac.new(settings.razorpay_key_secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def create_razorpay_refund(payment_id: str, amount_paise: int, idempotency_key: str) -> dict:
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(503, "Razorpay credentials are not configured.")
    if not payment_id.startswith("pay_") or amount_paise < 1 or not idempotency_key:
        raise HTTPException(422, "Invalid payment ID, refund amount or idempotency key.")
    try:
        response = httpx.post(f"https://api.razorpay.com/v1/payments/{quote(payment_id, safe='')}/refund",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            json={"amount": amount_paise, "notes": {"companion_refund_idempotency_key": idempotency_key}}, timeout=15)
        response.raise_for_status(); refund = response.json()
        return {"id": refund["id"], "payment_id": refund.get("payment_id", payment_id),
                "amount": refund.get("amount", amount_paise), "status": refund.get("status", "pending")}
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"Razorpay refund creation failed: {type(exc).__name__}")
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(502, "Razorpay returned an invalid refund response.") from exc


def verify_razorpay_webhook_signature(raw_body: bytes, signature: str) -> bool:
    """Verify Razorpay's signature against the exact raw request body."""
    secret = settings.razorpay_webhook_secret
    if not secret:
        raise HTTPException(503, "RAZORPAY_WEBHOOK_SECRET is not configured.")
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def fetch_razorpay_payment(payment_id: str, expected_order_id: str) -> dict:
    """Verify provider-side payment state; a valid signature alone is not treated as capture."""
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise HTTPException(503, "Razorpay credentials are not configured.")
    try:
        response = httpx.get(f"https://api.razorpay.com/v1/payments/{payment_id}",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret), timeout=15)
        response.raise_for_status(); payment = response.json()
        if payment.get("order_id") != expected_order_id:
            raise HTTPException(400, "Payment does not belong to this order.")
        return {"status": payment.get("status", "unknown"), "captured": payment.get("status") == "captured",
                "amount": payment.get("amount"), "currency": payment.get("currency"), "order_id": payment.get("order_id")}
    except HTTPException: raise
    except httpx.HTTPError as exc: raise HTTPException(502, f"Razorpay payment lookup failed: {type(exc).__name__}")


SOCIAL_PROVIDERS = {
    "google": {"client_id": "google_client_id", "client_secret": "google_client_secret", "redirect_uri": "google_redirect_uri", "authorize": "https://accounts.google.com/o/oauth2/v2/auth", "token": "https://oauth2.googleapis.com/token", "profile": "https://www.googleapis.com/oauth2/v3/userinfo", "scopes": "openid email profile https://www.googleapis.com/auth/youtube.upload"},
    "linkedin": {"client_id": "linkedin_client_id", "client_secret": "linkedin_client_secret", "redirect_uri": "linkedin_redirect_uri", "authorize": "https://www.linkedin.com/oauth/v2/authorization", "token": "https://www.linkedin.com/oauth/v2/accessToken", "profile": "https://api.linkedin.com/v2/userinfo", "scopes": "openid profile w_member_social"},
    "meta": {"client_id": "meta_client_id", "client_secret": "meta_client_secret", "redirect_uri": "meta_redirect_uri", "authorize": "", "token": "", "profile": "", "scopes": "instagram_basic instagram_content_publish pages_show_list pages_read_engagement"},
}

def _provider_config(provider: str) -> dict:
    if provider not in SOCIAL_PROVIDERS: raise HTTPException(404, "Unsupported social OAuth provider.")
    config=SOCIAL_PROVIDERS[provider]
    values={key:getattr(settings,field) for key,field in config.items() if key in {"client_id","client_secret","redirect_uri"}}
    if not values.get("client_id") or not values.get("client_secret") or not settings.oauth_state_secret:
        raise HTTPException(503, f"{provider.title()} OAuth client and OAUTH_STATE_SECRET must be configured.")
    config={**config,**values}
    if provider=="meta":
        version=settings.meta_graph_version.strip().strip("/")
        config["authorize"]=f"https://www.facebook.com/{version}/dialog/oauth"
        config["token"]=f"https://graph.facebook.com/{version}/oauth/access_token"
        config["profile"]=f"https://graph.facebook.com/{version}/me?fields=id,name"
        config["graph_base"]=f"https://graph.facebook.com/{version}"
    return config

def create_social_authorization(db: Session, provider: str) -> dict:
    config=_provider_config(provider)
    nonce=secrets.token_urlsafe(32);signature=hmac.new(settings.oauth_state_secret.encode(),f"{provider}:{nonce}".encode(),hashlib.sha256).hexdigest();state=nonce+"."+signature
    db.add(Resource(resource_type="oauth_state",title=f"{provider}-oauth-state",status="pending",payload={"provider":provider,"state_hash":oauth_state_hash(state),"expires_at":datetime.now(timezone.utc).timestamp()+600,"used":False}));db.commit()
    params={"client_id":config["client_id"],"redirect_uri":config["redirect_uri"],"response_type":"code","scope":config["scopes"].replace(" ",",") if provider=="meta" else config["scopes"],"state":state}
    if provider=="google": params.update({"access_type":"offline","prompt":"consent"})
    return {"provider":provider,"authorization_url":config["authorize"]+"?"+urlencode(params),"expires_in":600}

def complete_social_authorization(db: Session, provider: str, code: str, state: str) -> dict:
    config=_provider_config(provider)
    if not settings.oauth_state_secret or "." not in state: raise HTTPException(400,"OAuth state signature is invalid.")
    nonce,supplied=state.rsplit(".",1);expected=hmac.new(settings.oauth_state_secret.encode(),f"{provider}:{nonce}".encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,supplied): raise HTTPException(400,"OAuth state signature is invalid.")
    digest=oauth_state_hash(state);candidates=db.scalars(select(Resource).where(Resource.resource_type=="oauth_state",Resource.title==f"{provider}-oauth-state",Resource.status=="pending")).all()
    record=next((item for item in candidates if hmac.compare_digest(item.payload.get("state_hash",""),digest)),None)
    if not record or record.payload.get("used") or record.payload.get("expires_at",0)<datetime.now(timezone.utc).timestamp(): raise HTTPException(400,"OAuth state is invalid, expired or already used.")
    # OAuth callbacks are provider redirects and cannot rely on the browser
    # sending the Companion bearer token again. Bind the callback to the
    # principal that created the one-time state record.
    principal_id=record.owner_id
    if not principal_id:
        raise HTTPException(400,"OAuth state is not bound to a principal.")
    from app.models import UserIdentity
    identity=db.get(UserIdentity,principal_id)
    if not identity or not identity.is_active:
        raise HTTPException(401,"OAuth principal is inactive or unknown.")
    db.info["principal_id"]=principal_id
    record.status="consumed";record.payload={**record.payload,"used":True};db.commit()
    try:
        token_response=httpx.post(config["token"],data={"grant_type":"authorization_code","code":code,"redirect_uri":config["redirect_uri"],"client_id":config["client_id"],"client_secret":config["client_secret"]},headers={"Accept":"application/json"},timeout=20)
        token_response.raise_for_status();token_data=token_response.json();access=token_data.get("access_token")
        if not access: raise HTTPException(502,f"{provider.title()} did not return an access token.")
        if provider=="meta":
            long_lived=httpx.get(config["token"],params={"grant_type":"fb_exchange_token","client_id":config["client_id"],"client_secret":config["client_secret"],"fb_exchange_token":access},timeout=20)
            long_lived.raise_for_status();long_data=long_lived.json()
            if long_data.get("access_token"): token_data={**token_data,**long_data};access=long_data["access_token"]
        profile_response=httpx.get(config["profile"],headers={"Authorization":f"Bearer {access}","Accept":"application/json"},timeout=15)
        profile_response.raise_for_status();profile=profile_response.json()
        instagram_user_id=None;facebook_page_id=None;provider_access=access;refresh_ciphertext=encrypt_token(token_data["refresh_token"]) if token_data.get("refresh_token") else None
        if provider=="meta":
            pages_response=httpx.get(config["graph_base"]+"/me/accounts?fields=id,name,instagram_business_account,access_token",headers={"Authorization":f"Bearer {access}"},timeout=15)
            pages_response.raise_for_status();pages=pages_response.json().get("data",[])
            linked_page=next((page for page in pages if page.get("instagram_business_account",{}).get("id")),None)
            if not linked_page: raise HTTPException(409,"No Instagram professional account is linked to the authorized Facebook pages")
            instagram_user_id=linked_page["instagram_business_account"]["id"];facebook_page_id=linked_page.get("id");provider_access=linked_page.get("access_token")
            if not provider_access: raise HTTPException(409,"Meta did not return a Page access token for the linked Instagram account")
            refresh_ciphertext=encrypt_token(access)
        payload={"ciphertext":encrypt_token(provider_access),"refresh_ciphertext":refresh_ciphertext,"account":profile.get("name") or profile.get("email") or profile.get("sub") or profile.get("id"),"profile_id":profile.get("sub") or profile.get("id"),"scopes":token_data.get("scope",config["scopes"]).replace(","," ").split(),"expires_at":datetime.now(timezone.utc).timestamp()+int(token_data.get("expires_in",3600)),"token_type":token_data.get("token_type","Bearer"),"provider":provider,"instagram_user_id":instagram_user_id,"facebook_page_id":facebook_page_id}
    except HTTPException: raise
    except httpx.HTTPError as exc: raise HTTPException(502,f"{provider.title()} OAuth exchange failed: {type(exc).__name__}")
    title=f"{provider}-token";existing=db.scalars(select(Resource).where(Resource.resource_type=="integration_secret",Resource.title==title)).first()
    if existing: existing.payload=payload;existing.status="connected"
    else: db.add(Resource(resource_type="integration_secret",title=title,status="connected",payload=payload))
    db.commit()
    return {"provider":provider,"connected":True,"account":payload["account"],"scopes":payload["scopes"],"expires_at":payload["expires_at"]}

def social_integration_status(db: Session, provider: str) -> dict:
    row=db.scalar(select(Resource).where(Resource.resource_type=="integration_secret",Resource.title==f"{provider}-token",Resource.status=="connected"))
    return {"provider":provider,"connected":bool(row),"account":row.payload.get("account") if row else None,"scopes":row.payload.get("scopes",[]) if row else [],"expires_at":row.payload.get("expires_at") if row else None,"expired":bool(row and row.payload.get("expires_at",0)<datetime.now(timezone.utc).timestamp())}

def disconnect_integration(db: Session, provider: str) -> dict:
    """Remove this principal's locally stored provider credential; does not revoke it remotely."""
    allowed = {"github", *SOCIAL_PROVIDERS.keys()}
    if provider not in allowed:
        raise HTTPException(404, "Unsupported integration provider.")
    title = "github-token" if provider == "github" else f"{provider}-token"
    rows = db.scalars(select(Resource).where(
        Resource.resource_type == "integration_secret",
        Resource.title == title,
    )).all()
    for row in rows:
        db.delete(row)
    db.commit()
    return {
        "provider": provider,
        "connected": False,
        "local_credentials_removed": len(rows),
        "provider_access_revoked": False,
        "message": "Saved credentials were removed from Companion OS. Revoke the app's access in the provider account settings to invalidate the remote grant.",
    }

def _social_token(db: Session, provider: str) -> tuple[str,Resource]:
    row=db.scalar(select(Resource).where(Resource.resource_type=="integration_secret",Resource.title==f"{provider}-token",Resource.status=="connected"))
    if not row: raise HTTPException(409,f"{provider.title()} is not connected.")
    if provider=="meta" and row.payload.get("expires_at",0)<datetime.now(timezone.utc).timestamp()+7*86400:
        config=_provider_config(provider);user_token=decrypt_token(row.payload.get("refresh_ciphertext") or row.payload["ciphertext"])
        try:
            response=httpx.get(config["token"],params={"grant_type":"fb_exchange_token","client_id":config["client_id"],"client_secret":config["client_secret"],"fb_exchange_token":user_token},timeout=15);response.raise_for_status();data=response.json()
            user_token=data.get("access_token",user_token)
            pages_response=httpx.get(config["graph_base"]+"/me/accounts?fields=id,name,instagram_business_account,access_token",headers={"Authorization":f"Bearer {user_token}"},timeout=15);pages_response.raise_for_status();pages=pages_response.json().get("data",[])
            page=next((item for item in pages if item.get("id")==row.payload.get("facebook_page_id") and item.get("instagram_business_account",{}).get("id")==row.payload.get("instagram_user_id")),None)
            if not page or not page.get("access_token"): raise HTTPException(409,"The linked Instagram Page token could not be refreshed; reconnect Meta.")
            row.payload={**row.payload,"ciphertext":encrypt_token(page["access_token"]),"refresh_ciphertext":encrypt_token(user_token),"expires_at":datetime.now(timezone.utc).timestamp()+int(data.get("expires_in",5184000))};db.commit()
        except HTTPException: raise
        except httpx.HTTPError as exc: raise HTTPException(502,f"Meta token extension failed: {type(exc).__name__}")
    if row.payload.get("expires_at",0)<datetime.now(timezone.utc).timestamp()+120 and row.payload.get("refresh_ciphertext") and provider in {"google", "linkedin"}:
        config=_provider_config(provider);refresh=decrypt_token(row.payload["refresh_ciphertext"])
        try:
            response=httpx.post(config["token"],data={"grant_type":"refresh_token","refresh_token":refresh,"client_id":config["client_id"],"client_secret":config["client_secret"]},timeout=15);response.raise_for_status();data=response.json()
            if data.get("access_token"):
                row.payload={**row.payload,"ciphertext":encrypt_token(data["access_token"]),"expires_at":datetime.now(timezone.utc).timestamp()+int(data.get("expires_in",3600))};db.commit()
        except httpx.HTTPError as exc: raise HTTPException(502,f"{provider.title()} token refresh failed: {type(exc).__name__}")
    if row.payload.get("expires_at",0)<datetime.now(timezone.utc).timestamp(): raise HTTPException(409,f"{provider.title()} token expired; reconnect the integration.")
    return decrypt_token(row.payload["ciphertext"]),row

def publish_linkedin_text_post(db: Session, content: str) -> dict:
    if not 20<=len(content.strip())<=3000: raise HTTPException(422,"LinkedIn text posts must contain 20–3,000 characters.")
    token,row=_social_token(db,"linkedin");profile_id=row.payload.get("profile_id")
    if not profile_id: raise HTTPException(409,"LinkedIn profile ID is missing; reconnect the integration.")
    headers={"Authorization":f"Bearer {token}","Content-Type":"application/json","X-Restli-Protocol-Version":"2.0.0","LinkedIn-Version":settings.linkedin_api_version}
    body={"author":f"urn:li:person:{profile_id}","commentary":content,"visibility":"PUBLIC","distribution":{"feedDistribution":"MAIN_FEED","targetEntities":[],"thirdPartyDistributionChannels":[]},"lifecycleState":"PUBLISHED","isReshareDisabledByAuthor":False}
    try:
        response=httpx.post("https://api.linkedin.com/rest/posts",headers=headers,json=body,timeout=20);response.raise_for_status()
        return {"provider":"linkedin","published":True,"post_id":response.headers.get("x-restli-id"),"status":"published"}
    except httpx.HTTPError as exc: raise HTTPException(502,f"LinkedIn publishing failed: {type(exc).__name__}")


def publish_youtube_video(db: Session, title: str, description: str, file_obj, mime_type: str, size_bytes: int, privacy_status: str="private") -> dict:
    """Stream a local video through YouTube's resumable upload protocol."""
    if not 1<=size_bytes<=250*1024*1024: raise HTTPException(413,"YouTube upload must be between 1 byte and 250 MB")
    if mime_type not in {"video/mp4","video/quicktime","video/webm"}: raise HTTPException(415,"Supported video types: MP4, MOV and WebM")
    if not 3<=len(title.strip())<=100 or len(description)>5000: raise HTTPException(422,"YouTube title must be 3–100 characters and description at most 5,000")
    if privacy_status not in {"private","unlisted","public"}: raise HTTPException(422,"Invalid YouTube privacy setting")
    token,_row=_social_token(db,"google")
    metadata={"snippet":{"title":title.strip(),"description":description[:5000],"categoryId":"28"},"status":{"privacyStatus":privacy_status,"selfDeclaredMadeForKids":False}}
    headers={"Authorization":f"Bearer {token}","Content-Type":"application/json; charset=UTF-8","X-Upload-Content-Type":mime_type,"X-Upload-Content-Length":str(size_bytes)}
    try:
        init=httpx.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",headers=headers,json=metadata,timeout=20)
        init.raise_for_status();upload_url=init.headers.get("Location")
        if not upload_url: raise HTTPException(502,"YouTube did not return a resumable upload URL")
        parsed=__import__("urllib.parse",fromlist=["urlsplit"]).urlsplit(upload_url)
        if parsed.scheme!="https" or parsed.hostname not in {"www.googleapis.com","youtube.googleapis.com","upload.youtube.com"}: raise HTTPException(502,"YouTube returned an unexpected upload host")
        file_obj.seek(0)
        def chunks():
            while True:
                chunk=file_obj.read(1024*1024)
                if not chunk: break
                yield chunk
        upload=httpx.put(upload_url,headers={"Authorization":f"Bearer {token}","Content-Type":mime_type,"Content-Length":str(size_bytes)},content=chunks(),timeout=httpx.Timeout(300,connect=20))
        upload.raise_for_status();result=upload.json()
        video_id=result.get("id") if isinstance(result,dict) else None
        if not video_id: raise HTTPException(502,"YouTube upload completed without a video ID")
        return {"provider":"youtube","published":True,"video_id":video_id,"url":f"https://www.youtube.com/watch?v={video_id}","privacy_status":result.get("status",{}).get("privacyStatus",privacy_status),"status":"uploaded"}
    except HTTPException: raise
    except httpx.HTTPError as exc: raise HTTPException(502,f"YouTube resumable upload failed: {type(exc).__name__}")


def publish_instagram_image(db: Session, caption: str, image_url: str) -> dict:
    if not 1<=len(caption.strip())<=2200: raise HTTPException(422,"Instagram caption must contain 1–2,200 characters")
    parsed=__import__("urllib.parse",fromlist=["urlsplit"]).urlsplit(image_url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password: raise HTTPException(422,"Instagram image URL must be a public HTTPS URL without embedded credentials")
    try:
        import ipaddress
        try:
            address=ipaddress.ip_address(parsed.hostname)
            if not address.is_global: raise HTTPException(422,"Private or non-public IP addresses are not allowed for Instagram media URLs")
        except ValueError:
            if parsed.hostname.lower().endswith((".local",".internal",".localhost")): raise HTTPException(422,"Private hostnames are not allowed for Instagram media URLs")
    except ImportError: pass
    token,row=_social_token(db,"meta");ig_id=row.payload.get("instagram_user_id")
    if not ig_id: raise HTTPException(409,"Connected Meta account has no linked Instagram professional account")
    config=_provider_config("meta");base=config["graph_base"]
    try:
        container=httpx.post(f"{base}/{quote(ig_id,safe='')}/media",headers={"Authorization":f"Bearer {token}"},data={"image_url":image_url,"caption":caption[:2200]},timeout=30)
        container.raise_for_status();creation_id=container.json().get("id")
        if not creation_id: raise HTTPException(502,"Meta did not return an Instagram media container ID")
        published=httpx.post(f"{base}/{quote(ig_id,safe='')}/media_publish",headers={"Authorization":f"Bearer {token}"},data={"creation_id":creation_id},timeout=30)
        published.raise_for_status();result=published.json();media_id=result.get("id")
        if not media_id: raise HTTPException(502,"Meta did not return a published Instagram media ID")
        return {"provider":"instagram","published":True,"media_id":media_id,"status":"published"}
    except HTTPException: raise
    except httpx.HTTPError as exc: raise HTTPException(502,f"Instagram media publishing failed: {type(exc).__name__}")
