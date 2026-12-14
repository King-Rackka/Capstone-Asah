
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints


SentimentText = Annotated[
    str,
    StringConstraints(
        strict=True,
        strip_whitespace=True,
        min_length=1,
        max_length=2000,
    ),
]


class SentimentRequest(BaseModel):
    text: SentimentText


class SentimentResponse(BaseModel):
    label: Literal["positif", "negatif"]
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
    )
