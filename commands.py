from pydantic import BaseModel
from typing import Optional

class CreateOrderCommand(BaseModel):
    customer_id: str
    shipping_address: str

class AddItemCommand(BaseModel):
    order_id: str
    product_id: str
    quantity: int
    price: float

class RemoveItemCommand(BaseModel):
    order_id: str
    product_id: str

class ConfirmOrderCommand(BaseModel):
    order_id: str

class CancelOrderCommand(BaseModel):
    order_id: str
    reason: Optional[str] = None

class ShipOrderCommand(BaseModel):
    order_id: str
    tracking_number: Optional[str] = None

class DeliverOrderCommand(BaseModel):
    order_id: str
