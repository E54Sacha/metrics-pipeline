from datetime import date

from pydantic import BaseModel, Field


class Measurement(BaseModel):
    """One number about one thing on one day: the shape every source is turned into."""

    source: str
    project: str
    metric: str
    day: date
    value: float = Field(ge=0, allow_inf_nan=False)


class NotPublishedYet(Exception):
    """The source has nothing to read yet, and that's expected: not a failure."""
