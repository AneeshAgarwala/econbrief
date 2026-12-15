from pydantic import BaseModel, HttpUrl


class DataSourceCreate(BaseModel):
    name: str
    base_url: HttpUrl


class DataSourceResponse(BaseModel):
    id: int
    name: str
    base_url: str

    model_config = {
        "from_attributes": True
    }