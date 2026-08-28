
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.helath import check_database_health

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/backend")
def backend_health():
	return {"status": "ok"}


@router.get("/database")
def database_health(db: Session = Depends(get_db)):
	ok = check_database_health(db)
	if not ok:
		raise HTTPException(status_code=503, detail="database-unavailable")
	return {"status": "ok"}

