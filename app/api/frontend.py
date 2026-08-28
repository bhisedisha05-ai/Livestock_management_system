from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=["Frontend"])

templates = Jinja2Templates(directory="frontend/templates")

@router.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    return templates.TemplateResponse(
        request,
        "landing.html",
        {"request": request},
    )

@router.get("/auth", include_in_schema=False)
async def auth_redirect():
    return RedirectResponse(url="/auth/login")

@router.get("/auth/login", response_class=HTMLResponse)
async def auth_login_page(request: Request):
    return templates.TemplateResponse(
        request,
        "auth.html",
        {"request": request},
    )

@router.get("/auth/register", response_class=HTMLResponse)
async def auth_register_page(request: Request):
    return templates.TemplateResponse(
        request,
        "auth.html",
        {"request": request},
    )

@router.get("/auth/forgot-password", response_class=HTMLResponse)
async def auth_forgot_password_page(request: Request):
    return templates.TemplateResponse(
        request,
        "auth.html",
        {"request": request},
    )

@router.get("/auth/reset-password", response_class=HTMLResponse)
async def auth_reset_password_page(request: Request):
    return templates.TemplateResponse(
        request,
        "auth.html",
        {"request": request},
    )

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"request": request},
    )


@router.get("/animals-page", response_class=HTMLResponse)
async def animals_page(request: Request):
    return templates.TemplateResponse(
        request,
        "animals.html",
        {"request": request},
    )

@router.get("/treatments-page", response_class=HTMLResponse)
async def treatments_page(request: Request):            
    return templates.TemplateResponse(
        request,
        "treatment-tracking.html",
        {"request": request},
    )

@router.get("/lab-test-page", response_class=HTMLResponse)
async def lab_test_page(request: Request):            
    return templates.TemplateResponse(
        request,
        "lab-test.html",
        {"request": request},
    )

@router.get("/vet-dashboard", response_class=HTMLResponse)
async def vet_dashboard_page(request: Request):
    return templates.TemplateResponse(
        request,
        "vet-dashboard.html",
        {"request": request},
    )


@router.get("/lab-technician", response_class=HTMLResponse)
async def lab_technician_page(request: Request):
    return templates.TemplateResponse(
        request,
        "lab-technician.html",
        {"request": request},
    )
