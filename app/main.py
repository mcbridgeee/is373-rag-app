"""Throughline: the App Studio account base plus transcript retrieval for therapists."""

from datetime import date
import hashlib
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import branding, chat, database, security, history
from app import care
from app.features import accounts, ask, chat as chat_feature, demo, roles
from app.rag import answer, people
from app.rag.store import Index
from app.settings import Settings


def readable_date(iso: str) -> str:
    """2026-09-14 -> Sep 14, 2026; anything else is shown as given."""
    try:
        day = date.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso
    return f"{day:%b} {day.day}, {day.year}"


def readable_time(stamp: str) -> str:
    """A transcript timestamp, 00:01:03 -> 1:03 (01:02:03 stays 1:02:03)."""
    parts = str(stamp).split(":")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return stamp
    hours, minutes, seconds = (int(part) for part in parts)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


APP_ROOT = Path(__file__).resolve().parent


def create_app(settings=None, embedder=None, import_vectors=True):
    """Create an isolated testable app; no test uses real runtime data."""
    settings = settings or Settings.load()
    database.initialize(settings)
    with database.connect(settings) as connection:
        connection.executescript(care.SCHEMA)
        connection.executescript(history.SCHEMA)
        connection.executescript(chat.SCHEMA)
        chat.upgrade(connection)
    rag = Index(settings.rag_dir, embedder=embedder)
    imported = rag.import_directory(settings.corpus, vectors=import_vectors)
    # Uploaded versions win over the bundled ones, so a restart keeps them.
    uploaded = settings.rag_dir.parent / "uploads"
    if uploaded.is_dir():
        imported.update(rag.import_directory(uploaded, vectors=import_vectors))
    # Learn who each new or changed session mentions (needs GROQ_API_KEY; one call each).
    people.fill(rag)
    application = FastAPI(title="Throughline", docs_url=None, redoc_url=None)
    application.state.rag = rag
    application.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[urlsplit(settings.origin).hostname],
        www_redirect=False,
    )
    application.state.settings = settings
    application.state.current_user = security.authenticate
    application.state.brand = branding.load_brand
    application.state.templates = Jinja2Templates(directory=APP_ROOT / "templates")
    application.state.templates.env.filters["day"] = readable_date
    application.state.templates.env.filters["clock"] = readable_time
    # A short fingerprint of the static files, added to their URLs so browsers
    # that cached an older copy fetch the new one after a deploy.
    fingerprint = hashlib.sha256()
    for asset in sorted((APP_ROOT / "static").glob("*.*")):
        fingerprint.update(asset.read_bytes())
    application.state.templates.env.globals["asset_version"] = fingerprint.hexdigest()[
        :10
    ]
    application.include_router(accounts.router)
    application.include_router(roles.router)
    application.include_router(ask.router)
    application.include_router(chat_feature.router)
    application.include_router(demo.router)
    application.state.feature_flags = lambda: {
        "accounts": any(route.path == "/api/me" for route in accounts.router.routes),
        "roles": any(route.path == "/api/admin" for route in roles.router.routes),
    }
    application.mount(
        "/static", StaticFiles(directory=APP_ROOT / "static"), name="static"
    )

    @application.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, error: RequestValidationError):
        # FastAPI's default error can echo rejected input, including passwords.
        details = [
            {key: item[key] for key in ("loc", "msg", "type")}
            for item in error.errors()
        ]
        return JSONResponse({"detail": details}, status_code=422)

    @application.middleware("http")
    async def response_protections(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self'; connect-src 'self'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
        if not request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"
        else:
            # Recheck static files on every visit (cheap: the ETag usually
            # answers "not modified"), so a deploy is never hidden by a stale copy.
            response.headers["Cache-Control"] = "no-cache"
        if settings.mode == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    @application.get("/", include_in_schema=False)
    def home(request: Request):
        """There is no landing page: you arrive in the chat, or sign in first."""
        user = security.authenticate(request)
        if user is None:
            return RedirectResponse("/login", status_code=303)
        if user["role"] == "admin":
            return RedirectResponse("/admin", status_code=303)
        return RedirectResponse("/chat", status_code=303)

    @application.get("/manifest.webmanifest", include_in_schema=False)
    def manifest():
        """Lets a phone install the chat to its home screen and open it full screen."""
        brand = branding.load_brand()
        return JSONResponse(
            {
                "name": brand["name"],
                "short_name": brand["name"],
                "start_url": "/",
                "scope": "/",
                "display": "standalone",
                "background_color": "#F4F1EC",
                "theme_color": "#F4F1EC",
                "icons": [
                    {
                        "src": "/static/icon-192.png",
                        "sizes": "192x192",
                        "type": "image/png",
                    },
                    {
                        "src": "/static/icon-512.png",
                        "sizes": "512x512",
                        "type": "image/png",
                    },
                ],
            },
            media_type="application/manifest+json",
        )

    @application.get("/docs", include_in_schema=False)
    def api_map(request: Request):
        return application.state.templates.TemplateResponse(
            request=request, name="api.html", context={}
        )

    @application.get("/health")
    def health():
        # Counts and the startup import result let a restart or a repeated
        # import be checked on the hosted app without logging in.
        outcomes = {}
        for outcome in imported.values():
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
        return {
            "status": "ok",
            "mode": settings.mode,
            "sessions": len(rag.sessions()),
            "chunks": {
                "exchange": rag.chunk_count("exchange"),
                "fixed": rag.chunk_count("fixed"),
            },
            "startup_import": outcomes,
            "model": answer.model_name(),
        }

    @application.get("/brand.css", include_in_schema=False)
    def brand_css():
        return Response(branding.stylesheet(), media_type="text/css")

    return application
