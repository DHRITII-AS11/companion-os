from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings


class FakeResponse:
    def __init__(self, payload=None, headers=None, status=200):
        self._payload=payload or {};self.headers=headers or {};self.status_code=status
    def raise_for_status(self): return None
    def json(self): return self._payload


def test_linkedin_oauth_state_exchange_and_creator_publication(monkeypatch):
    import app.integrations as integrations
    monkeypatch.setattr(settings,"linkedin_client_id","client-id")
    monkeypatch.setattr(settings,"linkedin_client_secret","client-secret")
    monkeypatch.setattr(settings,"linkedin_redirect_uri","http://127.0.0.1:8000/api/v1/integrations/linkedin/callback")
    monkeypatch.setattr(settings,"oauth_state_secret","state-secret-for-tests")
    monkeypatch.setattr(settings,"token_encryption_key",Fernet.generate_key().decode())
    monkeypatch.setattr(settings,"social_success_url","http://localhost:5173/?integration=social-connected")
    monkeypatch.setattr(settings,"linkedin_api_version","202503")
    def token_exchange(*args,**kwargs): return FakeResponse({"access_token":"linkedin-access-token","expires_in":3600,"scope":"openid profile w_member_social"})
    def profile_lookup(*args,**kwargs): return FakeResponse({"sub":"member-123","name":"Companion Test Account"})
    monkeypatch.setattr(integrations.httpx,"post",token_exchange)
    monkeypatch.setattr(integrations.httpx,"get",profile_lookup)
    with TestClient(app) as client:
        connect=client.get("/api/v1/integrations/linkedin/connect")
        assert connect.status_code==200 and "linkedin.com/oauth" in connect.json()["authorization_url"]
        from urllib.parse import urlparse,parse_qs
        state=parse_qs(urlparse(connect.json()["authorization_url"]).query)["state"][0]
        callback=client.get("/api/v1/integrations/linkedin/callback",params={"code":"authorization-code","state":state},follow_redirects=False)
        assert callback.status_code==303
        status=client.get("/api/v1/integrations/linkedin/status").json()
        assert status["connected"] is True and status["account"]=="Companion Test Account"
        replay=client.get("/api/v1/integrations/linkedin/callback",params={"code":"again","state":state})
        assert replay.status_code==400
        draft=client.post("/api/v1/productivity/creator/drafts",json={"title":"Engineering learning update","platform":"LinkedIn","body":"A practical engineering lesson about designing idempotent APIs and validating retries safely."}).json()
        client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"review"})
        client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"ready","notes":"Technical claims reviewed."})
        published=[]
        def publish_request(url,**kwargs):
            published.append((url,kwargs))
            return FakeResponse({},headers={"x-restli-id":"urn:li:share:123"},status=201)
        monkeypatch.setattr(integrations.httpx,"post",publish_request)
        result=client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-linkedin",json={"confirm_publish":True})
        assert result.status_code==200
        assert result.json()["draft"]["status"]=="published"
        assert published[0][0]=="https://api.linkedin.com/rest/posts"
        assert published[0][1]["json"]["author"]=="urn:li:person:member-123"


def test_social_oauth_requires_provider_credentials(monkeypatch):
    monkeypatch.setattr(settings,"google_client_id","")
    monkeypatch.setattr(settings,"google_client_secret","")
    monkeypatch.setattr(settings,"oauth_state_secret","state-secret")
    with TestClient(app) as client:
        response=client.get("/api/v1/integrations/google/connect")
        assert response.status_code==503


def test_youtube_resumable_upload_requires_ready_draft_and_streams_video(monkeypatch):
    import app.integrations as integrations
    from app.db import SessionLocal
    from app.models import Resource
    import time
    monkeypatch.setattr(settings,"token_encryption_key",Fernet.generate_key().decode())
    with SessionLocal() as db:
        existing=db.query(Resource).filter(Resource.resource_type=="integration_secret",Resource.title=="google-token").first()
        if existing: db.delete(existing);db.commit()
        db.add(Resource(owner_id="local",resource_type="integration_secret",title="google-token",status="connected",payload={"ciphertext":integrations.encrypt_token("google-access-token"),"profile_id":"google-user","expires_at":time.time()+3600,"provider":"google"}))
        db.commit()
    init_calls=[];upload_calls=[]
    class InitResponse(FakeResponse):
        def __init__(self): super().__init__({},headers={"Location":"https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&upload_id=test"},status=200)
    class UploadResponse(FakeResponse):
        def __init__(self): super().__init__({"id":"video-123","status":{"privacyStatus":"unlisted"}},status=200)
    monkeypatch.setattr(integrations.httpx,"post",lambda url,**kwargs:init_calls.append((url,kwargs)) or InitResponse())
    monkeypatch.setattr(integrations.httpx,"put",lambda url,**kwargs:upload_calls.append((url,kwargs)) or UploadResponse())
    with TestClient(app) as client:
        draft=client.post("/api/v1/productivity/creator/drafts",json={"title":"YouTube API Demo","platform":"YouTube","body":"A technical walkthrough of the API and its deployment workflow."}).json()
        client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"review"})
        client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"ready","notes":"Video title, description and content reviewed."})
        result=client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-youtube",data={"title":"Companion API Demo","description":"A test video","privacy_status":"unlisted","confirm_publish":"true"},files={"file":("demo.mp4",b"\x00\x00\x00\x18ftypmp42fake-video","video/mp4")})
        assert result.status_code==200
        assert result.json()["publication"]["video_id"]=="video-123"
        assert result.json()["draft"]["status"]=="published"
        assert init_calls and upload_calls
        assert upload_calls[0][1]["headers"]["Content-Length"]==str(len(b"\x00\x00\x00\x18ftypmp42fake-video"))


def test_meta_oauth_discovers_instagram_business_account_and_publishes_image(monkeypatch):
    import app.integrations as integrations
    monkeypatch.setattr(settings,"meta_client_id","meta-client")
    monkeypatch.setattr(settings,"meta_client_secret","meta-secret")
    monkeypatch.setattr(settings,"meta_redirect_uri","http://127.0.0.1:8000/api/v1/integrations/meta/callback")
    monkeypatch.setattr(settings,"meta_graph_version","v22.0")
    monkeypatch.setattr(settings,"oauth_state_secret","meta-state-secret")
    monkeypatch.setattr(settings,"token_encryption_key",Fernet.generate_key().decode())
    def get_request(url,**kwargs):
        if "oauth/access_token" in url: return FakeResponse({"access_token":"meta-long-token","expires_in":5184000})
        if url.endswith("/me?fields=id,name"): return FakeResponse({"id":"fb-1","name":"Creator Page Owner"})
        if "/me/accounts" in url: return FakeResponse({"data":[{"id":"page-1","access_token":"meta-page-token","instagram_business_account":{"id":"ig-123"}}]})
        raise AssertionError(url)
    posts=[]
    def post_request(url,**kwargs):
        posts.append((url,kwargs))
        if url.endswith("/oauth/access_token"): return FakeResponse({"access_token":"meta-short-token","expires_in":3600})
        if url.endswith("/media"): return FakeResponse({"id":"container-1"})
        if url.endswith("/media_publish"): return FakeResponse({"id":"media-1"})
        raise AssertionError(url)
    monkeypatch.setattr(integrations.httpx,"get",get_request)
    monkeypatch.setattr(integrations.httpx,"post",post_request)
    with TestClient(app) as client:
        connect=client.get("/api/v1/integrations/meta/connect")
        assert connect.status_code==200 and "instagram_content_publish" in connect.json()["authorization_url"]
        from urllib.parse import urlparse,parse_qs
        state=parse_qs(urlparse(connect.json()["authorization_url"]).query)["state"][0]
        callback=client.get("/api/v1/integrations/meta/callback",params={"code":"meta-code","state":state},follow_redirects=False)
        assert callback.status_code==303
        status=client.get("/api/v1/integrations/meta/status").json()
        assert status["connected"] and status["account"]=="Creator Page Owner"
        draft=client.post("/api/v1/productivity/creator/drafts",json={"title":"Instagram visual update","platform":"Instagram","body":"A short caption describing the engineering project and what the visual demonstrates."}).json()
        client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"review"})
        client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/transition",json={"state":"ready","notes":"Caption and media reviewed."})
        published=client.post(f"/api/v1/productivity/creator/drafts/{draft['id']}/publish-instagram",json={"confirm_publish":True,"image_url":"https://images.example.com/project.jpg"})
        assert published.status_code==200
        assert published.json()["publication"]["media_id"]=="media-1"
        assert published.json()["draft"]["status"]=="published"
        assert posts[-2][0].endswith("/ig-123/media") and posts[-1][0].endswith("/ig-123/media_publish")
        assert posts[-2][1]["headers"]["Authorization"]=="Bearer meta-page-token"


def test_disconnect_removes_only_current_principals_saved_provider_credentials():
    from app.db import SessionLocal
    from app.models import Resource, UserIdentity
    providers = ["github", "google", "linkedin", "meta"]
    with SessionLocal() as db:
        if db.get(UserIdentity, "other-principal") is None:
            db.add(UserIdentity(id="other-principal", handle="other-principal", display_name="Other Principal"))
            db.flush()
        for provider in providers:
            title = "github-token" if provider == "github" else f"{provider}-token"
            db.add(Resource(owner_id="local", resource_type="integration_secret", title=title,
                status="connected", payload={"ciphertext": "encrypted-test-value", "account": "local-account"}))
            db.add(Resource(owner_id="other-principal", resource_type="integration_secret", title=title,
                status="connected", payload={"ciphertext": "other-encrypted-value", "account": "other-account"}))
        db.commit()
    with TestClient(app) as client:
        for provider in providers:
            response = client.delete(f"/api/v1/integrations/{provider}/disconnect")
            assert response.status_code == 200
            assert response.json()["connected"] is False
            assert response.json()["local_credentials_removed"] == 1
            assert response.json()["provider_access_revoked"] is False
            status = client.get(f"/api/v1/integrations/{provider}/status")
            assert status.status_code == 200 and status.json()["connected"] is False
    with SessionLocal() as db:
        remaining = db.query(Resource).filter(Resource.resource_type == "integration_secret",
            Resource.owner_id == "other-principal").all()
        assert len(remaining) == len(providers)
