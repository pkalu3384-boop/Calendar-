"""Standalone FastAPI entry point for Calvora Calendar Booking SaaS."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from booking import router as booking_router

ROOT = Path(__file__).resolve().parent

app = FastAPI(title="Calvora Calendar Booking", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.include_router(booking_router)


@app.middleware("http")
async def security_headers(request, call_next):
    if request.method in ("POST", "DELETE", "PUT", "PATCH"):
        origin = request.headers.get("origin")
        if origin:
            allowed = {str(request.base_url).rstrip("/")}
            fp = (request.headers.get("x-forwarded-proto") or "").split(",")[0].strip()
            fh = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip()
            if fp and fh:
                allowed.add(f"{fp}://{fh}")
            if origin not in allowed:
                return JSONResponse({"detail": "Cross-origin request rejected."}, 403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response


@app.get("/")
def root():
    return RedirectResponse("/bookings/login")
