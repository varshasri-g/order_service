import asyncio
import json
from typing import List, Dict, Any, Type
from eventstore_grpc.client import EventStoreDBClient
from eventstore_grpc.streams import NewEvent, StreamState
from eventstore_grpc.exceptions import StreamNoxExistError, WrongCurrentVersionError
from google.protobuf.json_format import ParseDict
from google.protobuf.wrappers_pb2 import Int64Value

from domain import BaseEvent, OrderCreated, ItemAdded, ItemRemoved, OrderConfirmed, OrderCancelled, OrderShipped, OrderDelivered
from config import Config
from logger import logger
from exceptions import ConcurrencyError

# Mapping of event_type to actual Event class
EVENT_TYPE_MAP: Dict[str, Type[BaseEvent]] = {
    "OrderCreated": OrderCreated,
    "ItemAdded": ItemAdded,
    "ItemRemoved": ItemRemoved,
    "OrderConfirmed": OrderConfirmed,
    "OrderCancelled": OrderCancelled,
    "OrderShipped": OrderShipped,
    "OrderDelivered": OrderDelivered,
}

def create_client():
    return EventStoreDBClient(
        target=f"{Config.EVENTSTORE_GRPC_HOST}:{Config.EVENTSTORE_GRPC_PORT}",
        insecure=True, # For local development; use mTLS in production
        username=Config.EVENTSTORE_USERNAME,
        password=Config.EVENTSTORE_PASSWORD,
    )

async def load_events(aggregate_id: str) -> List[BaseEvent]:
    client = create_client()
    stream_name = f"order-{aggregate_id}"
    events: List[BaseEvent] = []
    try:
        read_events = client.streams.read(stream_name=stream_name)
        async for event_data in read_events:
            # event_data.event.data is bytes, decode to utf-8
            data = json.loads(event_data.event.data.decode('utf-8'))
            event_type = event_data.event.type
            event_cls = EVENT_TYPE_MAP.get(event_type)
            if event_cls:
                events.append(event_cls(**data))
            else:
                logger.warning(f"Unknown event type: {event_type}")
    except StreamNoxExistError:
        logger.info(f"Stream {stream_name} does not exist. Starting new aggregate.")
    except Exception as e:
        logger.error(f"Error loading events for aggregate {aggregate_id}: {e}")
        raise
    finally:
        await client.close()
    return events

async def append_events(aggregate_id: str, expected_version: int, new_events: List[BaseEvent]):
    client = create_client()
    stream_name = f"order-{aggregate_id}"
    esdb_events = []

    for event in new_events:
        # Ensure the event has the correct aggregate_id and version
        event.aggregate_id = aggregate_id
        event.version = expected_version + new_events.index(event) + 1

        esdb_events.append(
            NewEvent(
                type=event.event_type,
                data=event.model_dump_json().encode('utf-8'),
                metadata=json.dumps(event.metadata).encode('utf-8') # Store metadata if any
            )
        )

    try:
        # Use StreamState.STREAM_EXISTS for expected_version > -1, otherwise NO_STREAM
        # Expected version for optimistic concurrency
        if expected_version == -1: # Creating a new stream
            expected_stream_state = StreamState.NO_STREAM
            logger.info(f"Appending events to new stream {stream_name}")
            await client.streams.append(
                stream_name=stream_name,
                expected_stream_state=expected_stream_state,
                events=esdb_events
            )
        else:
            expected_stream_state = StreamState.EXACTLY
            expected_revision_int64 = Int64Value(value=expected_version)
            logger.info(f"Appending events to stream {stream_name} with expected version {expected_version}")
            await client.streams.append(
                stream_name=stream_name,
                expected_stream_state=expected_stream_state,
                expected_revision=expected_revision_int64,
                events=esdb_events
            )
        logger.info(f"Successfully appended {len(new_events)} events to stream {stream_name}")
    except WrongCurrentVersionError as e:
        logger.error(f"Concurrency error for stream {stream_name}: Expected version {expected_version}, but actual version is different.")
        raise ConcurrencyError(f"Concurrency conflict: {e}")
    except Exception as e:
        logger.error(f"Error appending events to stream {stream_name}: {e}")
        raise
    finally:
        await client.close()
