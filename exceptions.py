class ConcurrencyError(Exception):
    """Raised when an optimistic concurrency check fails."""
    pass

class OrderError(Exception):
    """Base exception for order-related business rules."""
    pass

class OrderAlreadyConfirmedError(OrderError):
    """Raised when trying to modify an already confirmed order."""
    pass

class OrderAlreadyCancelledError(OrderError):
    """Raised when trying to modify an already cancelled order."""
    pass

class OrderAlreadyShippedError(OrderError):
    """Raised when trying to modify an already shipped order."""
    pass

class OrderAlreadyDeliveredError(OrderError):
    """Raised when trying to modify an already delivered order."""
    pass

class ItemNotFoundError(OrderError):
    """Raised when an item is not found in the order."""
    pass

class InvalidOrderStateError(OrderError):
    """Raised when an operation is performed on an order in an invalid state."""
    pass
