from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime
from exceptions import (
    OrderAlreadyConfirmedError,
    OrderAlreadyCancelledError,
    ItemNotFoundError,
    InvalidOrderStateError,
    OrderAlreadyShippedError,
    OrderAlreadyDeliveredError
)

# --- Value Objects ---
class OrderItem(BaseModel):
    product_id: str
    quantity: int
    price: float

# --- Base Event ---
class BaseEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    event_type: str
    aggregate_id: str
    version: int = 0  # Version of the aggregate after this event is applied
    metadata: Dict[str, Any] = Field(default_factory=dict)

# --- Domain Events ---
class OrderCreated(BaseEvent):
    event_type: str = "OrderCreated"
    customer_id: str
    shipping_address: str

class ItemAdded(BaseEvent):
    event_type: str = "ItemAdded"
    item: OrderItem

class ItemRemoved(BaseEvent):
    event_type: str = "ItemRemoved"
    product_id: str

class OrderConfirmed(BaseEvent):
    event_type: str = "OrderConfirmed"

class OrderCancelled(BaseEvent):
    event_type: str = "OrderCancelled"
    reason: Optional[str] = None

class OrderShipped(BaseEvent):
    event_type: str = "OrderShipped"
    tracking_number: Optional[str] = None

class OrderDelivered(BaseEvent):
    event_type: str = "OrderDelivered"


# --- Order Aggregate ---
class Order:
    def __init__(self, order_id: str):
        self.order_id = order_id
        self.customer_id: Optional[str] = None
        self.shipping_address: Optional[str] = None
        self.items: List[OrderItem] = []
        self.status: str = "PENDING"
        self.version: int = 0
        self.uncommitted_events: List[BaseEvent] = []

    @classmethod
    def create(cls, customer_id: str, shipping_address: str) -> 'Order':
        order_id = str(uuid.uuid4())
        order = cls(order_id)
        event = OrderCreated(
            aggregate_id=order_id,
            customer_id=customer_id,
            shipping_address=shipping_address,
            version=order.version + 1
        )
        order._apply(event)
        order.uncommitted_events.append(event)
        return order

    def _apply(self, event: BaseEvent):
        # Apply the event to change the aggregate's state
        handler_name = f"_apply_{event.event_type}"
        if hasattr(self, handler_name):
            getattr(self, handler_name)(event)
        else:
            raise ValueError(f"No handler for event type {event.event_type}")
        self.version = event.version

    def load_from_history(self, events: List[BaseEvent]):
        for event in events:
            self._apply(event)

    def _apply_OrderCreated(self, event: OrderCreated):
        self.customer_id = event.customer_id
        self.shipping_address = event.shipping_address
        self.status = "CREATED"

    def _apply_ItemAdded(self, event: ItemAdded):
        # Check if item already exists, then update quantity; otherwise add new
        for item in self.items:
            if item.product_id == event.item.product_id:
                item.quantity += event.item.quantity
                item.price = event.item.price # Update price in case it changed
                return
        self.items.append(event.item)

    def _apply_ItemRemoved(self, event: ItemRemoved):
        self.items = [item for item in self.items if item.product_id != event.product_id]

    def _apply_OrderConfirmed(self, event: OrderConfirmed):
        self.status = "CONFIRMED"

    def _apply_OrderCancelled(self, event: OrderCancelled):
        self.status = "CANCELLED"

    def _apply_OrderShipped(self, event: OrderShipped):
        self.status = "SHIPPED"
    
    def _apply_OrderDelivered(self, event: OrderDelivered):
        self.status = "DELIVERED"

    # --- Command Methods (Business Logic) ---

    def add_item(self, product_id: str, quantity: int, price: float):
        if self.status in ["CONFIRMED", "CANCELLED", "SHIPPED", "DELIVERED"]:
            raise OrderAlreadyConfirmedError("Cannot add items to a confirmed, cancelled, shipped or delivered order.")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        new_item = OrderItem(product_id=product_id, quantity=quantity, price=price)
        event = ItemAdded(
            aggregate_id=self.order_id,
            item=new_item,
            version=self.version + 1
        )
        self._apply(event)
        self.uncommitted_events.append(event)

    def remove_item(self, product_id: str):
        if self.status in ["CONFIRMED", "CANCELLED", "SHIPPED", "DELIVERED"]:
            raise OrderAlreadyConfirmedError("Cannot remove items from a confirmed, cancelled, shipped or delivered order.")
        if not any(item.product_id == product_id for item in self.items):
            raise ItemNotFoundError(f"Item with product_id {product_id} not found in order.")

        event = ItemRemoved(
            aggregate_id=self.order_id,
            product_id=product_id,
            version=self.version + 1
        )
        self._apply(event)
        self.uncommitted_events.append(event)

    def confirm(self):
        if self.status == "CONFIRMED":
            raise OrderAlreadyConfirmedError("Order is already confirmed.")
        if self.status == "CANCELLED":
            raise OrderAlreadyCancelledError("Cannot confirm a cancelled order.")
        if not self.items:
            raise InvalidOrderStateError("Cannot confirm an order with no items.")
        if self.status in ["SHIPPED", "DELIVERED"]:
            raise InvalidOrderStateError("Cannot confirm a shipped or delivered order.")

        event = OrderConfirmed(
            aggregate_id=self.order_id,
            version=self.version + 1
        )
        self._apply(event)
        self.uncommitted_events.append(event)

    def cancel(self, reason: Optional[str] = None):
        if self.status == "CANCELLED":
            raise OrderAlreadyCancelledError("Order is already cancelled.")
        if self.status in ["SHIPPED", "DELIVERED"]:
            raise OrderAlreadyShippedError("Cannot cancel a shipped or delivered order.")

        event = OrderCancelled(
            aggregate_id=self.order_id,
            reason=reason,
            version=self.version + 1
        )
        self._apply(event)
        self.uncommitted_events.append(event)

    def ship(self, tracking_number: Optional[str] = None):
        if self.status != "CONFIRMED":
            raise InvalidOrderStateError("Cannot ship an unconfirmed order.")
        if self.status == "SHIPPED":
            raise OrderAlreadyShippedError("Order is already shipped.")
        if self.status == "DELIVERED":
            raise OrderAlreadyDeliveredError("Order is already delivered.")

        event = OrderShipped(
            aggregate_id=self.order_id,
            tracking_number=tracking_number,
            version=self.version + 1
        )
        self._apply(event)
        self.uncommitted_events.append(event)

    def deliver(self):
        if self.status != "SHIPPED":
            raise InvalidOrderStateError("Cannot deliver an unshipped order.")
        if self.status == "DELIVERED":
            raise OrderAlreadyDeliveredError("Order is already delivered.")

        event = OrderDelivered(
            aggregate_id=self.order_id,
            version=self.version + 1
        )
        self._apply(event)
        self.uncommitted_events.append(event)
