"""Pure-ASGI request body size limiter; handles chunked bodies without buffering them."""
from starlette.responses import JSONResponse


class RequestBodyTooLarge(Exception):
    pass


class RequestSizeLimitMiddleware:
    def __init__(self, app, max_bytes: int = 1_048_576, upload_max_bytes: int = 12_582_912, media_upload_max_bytes: int = 268_435_456):
        self.app = app
        self.max_bytes = max(16_384, int(max_bytes))
        self.upload_max_bytes = max(self.max_bytes, int(upload_max_bytes))
        self.media_upload_max_bytes = max(self.upload_max_bytes, int(media_upload_max_bytes))

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        received = 0
        path=scope.get("path", "")
        is_knowledge_upload = scope.get("method") == "POST" and path == "/api/v1/academy/knowledge"
        is_academy_evidence_upload = scope.get("method") == "POST" and path == "/api/v1/academy/evidence/submit"
        is_media_upload = scope.get("method") == "POST" and path.startswith("/api/v1/productivity/creator/drafts/") and path.endswith("/publish-youtube")
        request_limit = self.media_upload_max_bytes if (is_media_upload or is_academy_evidence_upload) else self.upload_max_bytes if is_knowledge_upload else self.max_bytes

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message.get("type") == "http.request":
                received += len(message.get("body", b""))
                if received > request_limit:
                    raise RequestBodyTooLarge()
            return message

        try:
            await self.app(scope, limited_receive, send)
        except RequestBodyTooLarge:
            response = JSONResponse({"detail": "Request body exceeds configured size limit."}, status_code=413)
            await response(scope, receive, send)
