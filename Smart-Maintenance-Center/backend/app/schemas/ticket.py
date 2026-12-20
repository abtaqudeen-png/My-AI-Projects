
from pydantic import BaseModel, Field


class TicketAccept(BaseModel):
    pass


class TicketReject(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)
