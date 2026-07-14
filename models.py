from pydantic import BaseModel
from typing import Optional

class MessageRequest(BaseModel):
    session_id: Optional[str] = None
    message: str

class MessageResponse(BaseModel):
    reply: str
    session_id: Optional[str] = None
