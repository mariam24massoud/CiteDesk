"""Cloud entry point. Require a password for every route."""
import os
import secrets
from base64 import b64encode
from fastapi.responses import Response
from .main import app

password = os.environ.get("CITEDESK_PASSWORD", "")
if len(password)<24:
    raise RuntimeError("Set a strong CITEDESK_PASSWORD before starting cloud mode")
expected = b"Basic " + b64encode(("demo:"+password).encode())


@app.middleware("http")
async def require_login(request, call_next):
    header = request.headers.get("authorization","").encode("latin1")
    if not secrets.compare_digest(header, expected):
        return Response(status_code=401, headers={"WWW-Authenticate":'Basic realm="CiteDesk"'})
    if request.method not in ("GET","HEAD") and request.headers.get("sec-fetch-site")=="cross-site":
        return Response(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"]="no-store"
    return response
