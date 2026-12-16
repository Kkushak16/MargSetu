"""
Unified Backend Application Server (Member A + Member B Integration)
SIH26002 - MargSetu: Smart Logistics & Accessibility Platform

Integrates ML hazard prediction, hazard-aware routing, offline sync manager,
and edge mutator jobs into a single high-performance FastAPI service.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.ml.predict_api import app as predict_app
from src.backend.routing_api import router as routing_router
from src.backend.sync_api import router as sync_router
from src.backend.gateway import RateLimitAndAuthMiddleware

# Master Unified FastAPI App
app = FastAPI(
    title="MargSetu - Smart Logistics & Routing Platform",
    description="SIH26002 MDoNER Emergency Response & Highway Blockage Avoidance Engine",
    version="1.0.0"
)

# Enable CORS for Next.js & Mobile App integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add Rate-Limiting & Gateway middleware
app.add_middleware(RateLimitAndAuthMiddleware)

# Mount Routers
app.include_router(routing_router)
app.include_router(sync_router)

# Mount ML Predict Endpoints from Member A
app.mount("/ml", predict_app)


# Serve static frontend files and control room dashboard
import os
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

# Candidate paths for index.html in Vercel Serverless environment
INDEX_HTML_CANDIDATES = [
    os.path.abspath("index.html"),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "index.html")),
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "public", "index.html")),
    os.path.abspath(os.path.join(os.getcwd(), "src", "frontend", "public", "index.html")),
    os.path.abspath("src/frontend/public/index.html"),
    "/var/task/index.html",
    "/var/task/src/frontend/public/index.html"
]


def _find_index_html():
    for p in INDEX_HTML_CANDIDATES:
        if os.path.exists(p):
            return p
    return None

# Only the public assets folder: mounting the repo root exposed .env*, source and data files.
frontend_public_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "public"))

if os.path.isdir(frontend_public_dir):
    try:
        app.mount("/static", StaticFiles(directory=frontend_public_dir), name="static")
    except Exception:
        pass

from fastapi import Request
from fastapi.responses import PlainTextResponse, Response
from src.backend.html_content import INDEX_HTML_STR
from src.backend import seo


def _base_url(request: Request) -> str:
    # Vercel terminates TLS at the edge; trust its forwarded proto/host for absolute URLs.
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host", request.headers.get("host", request.url.netloc))
    return f"{proto}://{host}"


@app.get("/dashboard", response_class=HTMLResponse)
@app.get("/api/index.py", response_class=HTMLResponse)
@app.get("/api", response_class=HTMLResponse)
@app.get("/", response_class=HTMLResponse)
def root_dashboard(request: Request):
    content = INDEX_HTML_STR
    index_path = _find_index_html()
    if index_path:
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception:
            pass
    return HTMLResponse(content=seo.inject(content, _base_url(request)), status_code=200)


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots(request: Request):
    return seo.robots_txt(_base_url(request))


@app.get("/sitemap.xml")
def sitemap(request: Request):
    return Response(seo.sitemap_xml(_base_url(request)), media_type="application/xml")


@app.get("/llms.txt", response_class=PlainTextResponse)
def llms(request: Request):
    return seo.llms_txt(_base_url(request))



@app.get("/health")
def health():
    return {
        "status": "healthy",
        "backend": "online",
        "database": "connected"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.backend.app:app", host="0.0.0.0", port=8000, reload=True)
