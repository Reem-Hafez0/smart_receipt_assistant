from typing import Literal, Optional

from pydantic import BaseModel

Category = Literal["groceries", "restaurant", "transport", "shopping", "health", "other"]


class Item(BaseModel):
    name: str
    price: float


class Receipt(BaseModel):
    merchant: str
    date: str          # YYYY-MM-DD
    items: list[Item]
    subtotal: float
    total: float
    category: Category


class Route(BaseModel):
    route: Literal["calculate", "search"]


class CalcSpec(BaseModel):
    operation: Literal["sum", "count", "average", "max"]
    category: Optional[Category] = None
    merchant: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class AskRequest(BaseModel):
    session_id: str
    question: str