
from fastapi import FastAPI

from fastapi.staticfiles import StaticFiles

from app.api.health import router as health_router
from app.api.users import router as users_router
from app.api.animals import router as animals_router
from app.api.animal_breeds import router as animal_breeds_router
from app.api.treatment_tracking import router as treatment_router
from app.api.treatment_request import router as treatment_request_router
from app.api.medicines import router as medicines_router
from app.api.lab_tests import router as lab_tests_router
from app.api.lab_test_types import router as lab_test_types_router
from app.api.lab_test_requests import router as lab_test_requests_router
from app.api.frontend import router as frontend_router

app = FastAPI(title="SIH-2026007 API")

app.mount(
    "/static",
    StaticFiles(directory="frontend/static"),
    name="static"
)

app.include_router(health_router)
app.include_router(users_router)
app.include_router(animal_breeds_router)
app.include_router(animals_router)
app.include_router(treatment_router)
app.include_router(treatment_request_router)
app.include_router(medicines_router)
app.include_router(lab_tests_router)
app.include_router(lab_test_types_router)
app.include_router(lab_test_requests_router)
app.include_router(frontend_router)

# Ensure DB tables exist (imports model modules and creates tables)
from app.db.session import create_tables

create_tables()


if __name__ == "__main__":
	import uvicorn

	uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

