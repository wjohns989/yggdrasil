import asyncio
from typing import Callable, List, Dict, Any, Awaitable
from pydantic import BaseModel, Field
from datetime import datetime, timezone

class Event(BaseModel):
    """Base class for all system events."""
    id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    type: str
    source: str
    payload: Dict[str, Any]

class EventBus:
    """
    Asynchronous In-Memory Event Bus.
    """
    def __init__(self):
        self._subscribers: Dict[str, List[Callable[[Event], Awaitable[None]]]] = {}

    def subscribe(self, event_type: str, handler: Callable[[Event], Awaitable[None]]):
        """Register an async handler for a specific event type."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)

    async def publish(self, event: Event):
        """Publish an event to all subscribers."""
        if event.type in self._subscribers:
            handlers = self._subscribers[event.type]
            # Execute handlers concurrently
            await asyncio.gather(*[h(event) for h in handlers], return_exceptions=True)

    async def publish_sync(self, event: Event):
        """
        Sync wrapper for publish (mostly for non-async contexts, 
        though we should prefer async).
        Warning: This blocks until completion if called from async loop incorrectly.
        """
        # In a real app, you might fire-and-forget or use a queue.
        # Here we just await it.
        await self.publish(event)

# Global Bus
bus = EventBus()