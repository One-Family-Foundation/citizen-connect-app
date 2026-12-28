from pydantic import BaseModel, Field, ConfigDict


class Feedback(BaseModel):

    rating: int = Field(ge=1, le=5)
    improvement_description: str | None = None
    other_feedback: str | None = None