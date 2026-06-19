# Event-Sourced Order Management System (Command Side)

This project implements the command side of an Event-Sourced Order Management System using Python and EventStoreDB.
It demonstrates how to handle commands, apply business logic to an Order aggregate, and persist domain events.

## Features

- **Command Handling**: Processes commands like `CreateOrder`, `AddItem`, `ConfirmOrder`, `CancelOrder`, etc.
- **Order Aggregate**: Reconstructs state from events, validates business rules, and generates new domain events.
- **EventStoreDB Integration**: Uses EventStoreDB as the event store for persisting and loading events.
- **Optimistic Concurrency Control**: Ensures data consistency using aggregate versioning.
- **Structured Logging**: Provides JSON-formatted logs for better observability.
- **Containerization**: Includes a Dockerfile for easy deployment.

## Project Structure

```
order_management_system/
├── main.py                     # Entry point for the command processor demo
├── domain.py                   # Order Aggregate, events, and value objects
├── commands.py                 # Command definitions
├── command_handlers.py         # Logic to handle commands, load/save aggregate
├── eventstore_client.py        # Wrapper for EventStoreDB operations
├── exceptions.py               # Custom exceptions
├── logger.py                   # Logging configuration
├── config.py                   # Configuration and environment variables
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Docker container definition
└── README.md                   # Project documentation
└── env_variables.json          # Environment variable definitions
```

## Setup and Run

### Prerequisites

- Python 3.10+
- Docker (for running EventStoreDB and the application)

### 1. Start EventStoreDB (using Docker)

First, start an EventStoreDB instance. You can use the following Docker command:

```bash
docker run -d --name eventstore-local -p 2113:2113 -p 1113:1113 \
    -e EVENTSTORE_CLUSTER_SIZE=1 \
    -e EVENTSTORE_RUN_PROJECTIONS=All \
    -e EVENTSTORE_ENABLE_EXTERNAL_TCP=true \
    -e EVENTSTORE_ENABLE_ATOM_PUB_OVER_HTTP=true \
    eventstore/eventstore:22.10.0-buster-slim
```

Wait a moment for EventStoreDB to start up. You can check its health by visiting `http://localhost:2113` in your browser.
Default credentials: `admin`/`changeit`.

### 2. Build and Run the Application (using Docker)

Navigate to the `order_management_system` directory where the `Dockerfile` is located.

```bash
cd varsha@MVARSHA:~/Downloads/testing3/order_management_system
docker build -t order-management-commands .
```

Then, run the application container, linking it to your EventStoreDB instance and providing necessary environment variables:

```bash
docker run --network host --name order-management-app \
    -e EVENTSTORE_GRPC_HOST=localhost \
    -e EVENTSTORE_GRPC_PORT=2113 \
    -e EVENTSTORE_USERNAME=admin \
    -e EVENTSTORE_PASSWORD=changeit \
    -e LOG_LEVEL=INFO \
    order-management-commands
```

*(Note: `--network host` simplifies local testing by allowing containers to access services on `localhost`. For production, use a Docker network and refer to EventStoreDB by its service name.)*

### 3. Run Locally (without Docker for the application)

1.  **Start EventStoreDB** as described above.

2.  **Install dependencies**:
    ```bash
    cd varsha@MVARSHA:~/Downloads/testing3/order_management_system
    pip install -r requirements.txt
    ```

3.  **Set environment variables** (or create a `.env` file in the project root):
    ```bash
    export EVENTSTORE_GRPC_HOST=localhost
    export EVENTSTORE_GRPC_PORT=2113
    export EVENTSTORE_USERNAME=admin
    export EVENTSTORE_PASSWORD=changeit
    export LOG_LEVEL=INFO
    ```

4.  **Run the application**:
    ```bash
    python main.py
    ```

## Environment Variables

The application uses the following environment variables:

- `EVENTSTORE_GRPC_HOST`: Hostname or IP address of the EventStoreDB gRPC endpoint. (e.g., `localhost`)
- `EVENTSTORE_GRPC_PORT`: Port of the EventStoreDB gRPC endpoint. (e.g., `2113`)
- `EVENTSTORE_USERNAME`: Username for EventStoreDB authentication. (e.g., `admin`)
- `EVENTSTORE_PASSWORD`: Password for EventStoreDB authentication. (e.g., `changeit`)
- `LOG_LEVEL`: Minimum level for logging messages (e.g., `INFO`, `DEBUG`, `WARNING`, `ERROR`).

These are further detailed in `env_variables.json`.

## Testing

*(Currently, no specific test files are provided, but the structure allows for unit and integration tests under a `tests/` directory.)*

To run tests (when implemented):

```bash
# Example using pytest
pip install pytest
pytest
```
