from pydantic import BaseModel, Field


class TestRecordCreate(BaseModel):
    title: str = Field(
        min_length=3, max_length=100, description="Title of the test record"
    )

    description: str | None = Field(
        default=None, max_length=500, description="Optional description"
    )
