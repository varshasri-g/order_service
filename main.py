import asyncio
from commands import (
    CreateOrderCommand,
    AddItemCommand,
    RemoveItemCommand,
    ConfirmOrderCommand,
    CancelOrderCommand,
    ShipOrderCommand,
    DeliverOrderCommand
)
from command_handlers import dispatch_command
from logger import logger
from exceptions import OrderError, ConcurrencyError

async def main():
    logger.info("Starting Order Management System Command Side Demo")

    # 1. Create an Order
    create_command = CreateOrderCommand(customer_id="customer-123", shipping_address="123 Main St")
    try:
        order_id = await dispatch_command(create_command)
        logger.info(f"Created Order with ID: {order_id}")
    except Exception as e:
        logger.error(f"Failed to create order: {e}")
        return

    # 2. Add Items to the Order
    try:
        await dispatch_command(AddItemCommand(order_id=order_id, product_id="PROD-A", quantity=2, price=10.50))
        logger.info(f"Added PROD-A to order {order_id}")
        await dispatch_command(AddItemCommand(order_id=order_id, product_id="PROD-B", quantity=1, price=25.00))
        logger.info(f"Added PROD-B to order {order_id}")
    except OrderError as e:
        logger.error(f"Failed to add item: {e}")
    except ConcurrencyError as e:
        logger.error(f"Concurrency error adding item: {e}")

    # 3. Remove an Item (optional)
    # try:
    #     await dispatch_command(RemoveItemCommand(order_id=order_id, product_id="PROD-A"))
    #     logger.info(f"Removed PROD-A from order {order_id}")
    # except OrderError as e:
    #     logger.error(f"Failed to remove item: {e}")

    # 4. Confirm the Order
    try:
        await dispatch_command(ConfirmOrderCommand(order_id=order_id))
        logger.info(f"Confirmed order {order_id}")
    except OrderError as e:
        logger.error(f"Failed to confirm order: {e}")

    # 5. Ship the Order
    try:
        await dispatch_command(ShipOrderCommand(order_id=order_id, tracking_number="TRK-987654"))
        logger.info(f"Shipped order {order_id}")
    except OrderError as e:
        logger.error(f"Failed to ship order: {e}")

    # 6. Deliver the Order
    try:
        await dispatch_command(DeliverOrderCommand(order_id=order_id))
        logger.info(f"Delivered order {order_id}")
    except OrderError as e:
        logger.error(f"Failed to deliver order: {e}")

    # Example of a command that should fail (e.g., adding to a delivered order)
    logger.info(f"Attempting to add item to delivered order {order_id} (expected to fail)")
    try:
        await dispatch_command(AddItemCommand(order_id=order_id, product_id="PROD-C", quantity=1, price=5.00))
        logger.error(f"Unexpectedly added PROD-C to delivered order {order_id}")
    except OrderError as e:
        logger.info(f"Correctly prevented adding item to delivered order: {e}")

    # Example of cancelling an order
    create_command_2 = CreateOrderCommand(customer_id="customer-456", shipping_address="456 Oak Ave")
    try:
        order_id_2 = await dispatch_command(create_command_2)
        logger.info(f"Created another Order with ID: {order_id_2}")
        await dispatch_command(AddItemCommand(order_id=order_id_2, product_id="PROD-X", quantity=1, price=50.00))
        logger.info(f"Added PROD-X to order {order_id_2}")
        await dispatch_command(CancelOrderCommand(order_id=order_id_2, reason="Customer changed mind"))
        logger.info(f"Cancelled order {order_id_2}")
    except Exception as e:
        logger.error(f"Failed operations on order_id_2: {e}")

    logger.info("Order Management System Command Side Demo Finished")

if __name__ == "__main__":
    asyncio.run(main())
