from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.app.db.database import get_db
from backend.app.models import DataSource
from backend.app.schemas.data_source import (
    DataSourceCreate,
    DataSourceResponse
)

router = APIRouter()


@router.post(
    "/",
    response_model=DataSourceResponse,
    status_code=201
)
def create_data_source(
    source: DataSourceCreate,
    db: Session = Depends(get_db)
):

    new_source = DataSource(
        name=source.name,
        base_url=str(source.base_url)
    )

    try:
        db.add(new_source)
        db.commit()
        db.refresh(new_source)

        return new_source

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A data source with this name already exists."
        )


@router.get("/", response_model=list[DataSourceResponse])
def get_data_sources(db: Session = Depends(get_db)):

    sources = db.query(DataSource).all()

    return sources