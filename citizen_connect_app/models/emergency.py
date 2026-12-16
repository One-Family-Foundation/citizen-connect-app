from typing import Optional
from pydantic import BaseModel


class Emergency(BaseModel):
    country: str
    icon: str
    title: str
    description: str
    number: str