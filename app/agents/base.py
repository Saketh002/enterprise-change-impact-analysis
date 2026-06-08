from abc import ABC, abstractmethod

from app.workflow.state import DeliveryState


class Agent(ABC):
    name: str

    @abstractmethod
    async def run(self, state: DeliveryState) -> DeliveryState:
        """Run one workflow step and return a partial state update."""

