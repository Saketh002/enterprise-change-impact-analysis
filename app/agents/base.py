from abc import ABC, abstractmethod

from app.workflow.state import DeliveryState


class Agent(ABC):
    """One workflow node. ``run`` returns a *partial* state update that
    LangGraph merges into the shared DeliveryState via its reducers."""

    name: str

    @abstractmethod
    async def run(self, state: DeliveryState) -> DeliveryState:
        """Run one workflow step and return a partial state update."""
