import asyncio
from typing import Dict, Type, Callable

from domain import Order, BaseEvent, OrderItem
from commands import (
    CreateOrderCommand,
    AddItemCommand,
    RemoveItemCommand,
    ConfirmOrderCommand,
    CancelOrderCommand,
    ShipOrderCommand,
    DeliverOrderCommand,
)
from eventstore_client import load_events, append_events
from logger import logger
from exceptions import ConcurrencyError, OrderError

class CommandHandler:
    async def handle_create_order(self, command: CreateOrderCommand) -> str:
        logger.info(f"Handling CreateOrderCommand for customer {command.customer_id}")
        # For CreateOrder, aggregate does not exist yet, so expected_version is -1
        order = Order.create(command.customer_id, command.shipping_address)
        try:
            await append_events(order.order_id, -1, order.uncommitted_events)
            logger.info(f"Order {order.order_id} created successfully.")
            return order.order_id
        except ConcurrencyError:
            logger.error(f"Concurrency conflict when creating order for customer {command.customer_id}. Retrying...")
            # In a real system, you might implement a retry mechanism or return an error.
            raise
        except Exception as e:
            logger.error(f"Error creating order for customer {command.customer_id}: {e}")
            raise

    async def _handle_existing_order_command(self, order_id: str, command_func: Callable[[Order], None]):
        retry_attempts = 3
        for attempt in range(retry_attempts):
            try:
                events = await load_events(order_id)
                if not events:
                    raise OrderError(f"Order with ID {order_id} not found.")

                order = Order(order_id)
                order.load_from_history(events)
                initial_version = order.version

                command_func(order) # Apply the command to the aggregate

                if order.uncommitted_events:
                    await append_events(order.order_id, initial_version, order.uncommitted_events)
                    logger.info(f"Successfully handled command for order {order_id}. Events appended.")
                else:
                    logger.info(f"Command for order {order_id} resulted in no new events.")
                return

            except ConcurrencyError:
                logger.warning(f"Concurrency conflict for order {order_id}, attempt {attempt + 1}/{retry_attempts}. Retrying...")
                await asyncio.sleep(0.1 * (2 ** attempt)) # Exponential backoff
            except OrderError as e:
                logger.error(f"Business rule violation for order {order_id}: {e}")
                raise
            except Exception as e:
                logger.error(f"Error handling command for order {order_id}: {e}")
                raise
        raise ConcurrencyError(f"Failed to handle command for order {order_id} after {retry_attempts} attempts due to concurrency.")

    async def handle_add_item(self, command: AddItemCommand):
        logger.info(f"Handling AddItemCommand for order {command.order_id}, product {command.product_id}")
        await self._handle_existing_order_command(
            command.order_id, 
            lambda order: order.add_item(command.product_id, command.quantity, command.price)
        )

    async def handle_remove_item(self, command: RemoveItemCommand):
        logger.info(f"Handling RemoveItemCommand for order {command.order_id}, product {command.product_id}")
        await self._handle_existing_order_command(
            command.order_id, 
            lambda order: order.remove_item(command.product_id)
        )

    async def handle_confirm_order(self, command: ConfirmOrderCommand):
        logger.info(f"Handling ConfirmOrderCommand for order {command.order_id}")
        await self._handle_existing_order_command(
            command.order_id, 
            lambda order: order.confirm()
        )

    async def handle_cancel_order(self, command: CancelOrderCommand):
        logger.info(f"Handling CancelOrderCommand for order {command.order_id}")
        await self._handle_existing_order_command(
            command.order_id, 
            lambda order: order.cancel(command.reason)
        )

    async def handle_ship_order(self, command: ShipOrderCommand):
        logger.info(f"Handling ShipOrderCommand for order {command.order_id}")
        await self._handle_existing_order_command(
            command.order_id,
            lambda order: order.ship(command.tracking_number)
        )
    
    async def handle_deliver_order(self, command: DeliverOrderCommand):
        logger.info(f"Handling DeliverOrderCommand for order {command.order_id}")
        await self._handle_existing_order_command(
            command.order_id,
            lambda order: order.deliver()
        )


# Command dispatcher (can be used to route commands)
COMMAND_HANDLERS: Dict[Type, Callable] = {
    CreateOrderCommand: CommandHandler().handle_create_order,
    AddItemCommand: CommandHandler().handle_add_item,
    RemoveItemCommand: CommandHandler().handle_remove_item,
    ConfirmOrderCommand: CommandHandler().handle_confirm_order,
    CancelOrderCommand: CommandHandler().handle_cancel_order,
    ShipOrderCommand: CommandHandler().handle_ship_order,
    DeliverOrderCommand: CommandHandler().handle_deliver_order,
}

async def dispatch_command(command):
    handler = COMMAND_HANDLERS.get(type(command))
    if not handler:
        raise ValueError(f"No handler registered for command type {type(command)}")
    return await handler(command)
