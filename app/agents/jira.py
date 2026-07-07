from app.agents.base import Agent
from app.mcp.registry import McpRegistry
from app.schemas import TicketResult
from app.workflow.state import DeliveryState


class JiraAgent(Agent):
    """Creates the backlog in JIRA through the JIRA MCP server, preserving
    the epic -> story -> task hierarchy with issue links."""

    name = "jira"

    def __init__(self, registry: McpRegistry) -> None:
        self.registry = registry

    async def run(self, state: DeliveryState) -> DeliveryState:
        tickets: list[TicketResult] = []
        errors: list[str] = []
        key_by_task_id: dict[str, str] = {}

        # Parents first so children can link to them.
        tasks = sorted(
            state.get("tasks", []),
            key=lambda task: 0 if task.parent_id is None else 1,
        )
        for task in tasks:
            parent_key = key_by_task_id.get(task.parent_id) if task.parent_id else None
            try:
                result = await self.registry.create_ticket(task, parent_key=parent_key)
            except Exception as error:  # noqa: BLE001
                errors.append(f"Ticket creation failed for '{task.title}': {error}")
                continue
            key = result.get("key") or result.get("external_id", "UNKNOWN")
            key_by_task_id[task.id] = key
            linked: list[str] = []
            if parent_key:
                try:
                    await self.registry.link_tickets(key, parent_key, "is child of")
                    linked.append(parent_key)
                except Exception as error:  # noqa: BLE001
                    errors.append(f"Linking {key} -> {parent_key} failed: {error}")
            tickets.append(
                TicketResult(
                    external_id=key,
                    task_id=task.id,
                    url=result.get("url"),
                    status=result.get("status", "created"),
                    linked_to=linked,
                )
            )
        update: DeliveryState = {"tickets": tickets, "completed_phases": ["jira"]}
        if errors:
            update["errors"] = errors
        return update
