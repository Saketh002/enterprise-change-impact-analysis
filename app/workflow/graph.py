from collections.abc import Callable
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.agents.estimation import EstimationAgent
from app.agents.impact import ImpactAnalysisAgent
from app.agents.jira import JiraAgent
from app.agents.planning import PlanningAgent
from app.agents.requirements import RequirementAnalysisAgent
from app.agents.retrieval import DocumentationRetrievalAgent
from app.agents.risk import RiskAgent
from app.agents.supervisor import SupervisorAgent
from app.workflow.state import DeliveryState


def build_delivery_graph(
    supervisor: SupervisorAgent,
    requirement_agent: RequirementAnalysisAgent,
    documentation_agent: DocumentationRetrievalAgent,
    impact_agent: ImpactAnalysisAgent,
    planning_agent: PlanningAgent,
    risk_agent: RiskAgent,
    estimation_agent: EstimationAgent,
    jira_agent: JiraAgent,
    checkpointer: MemorySaver | None = None,
) -> Any:
    graph = StateGraph(DeliveryState)

    graph.add_node("agent_supervisor", supervisor.run)
    graph.add_node("agent_requirements", requirement_agent.run)
    graph.add_node("agent_documentation", documentation_agent.run)
    graph.add_node("agent_impact", impact_agent.run)
    graph.add_node("agent_planning", planning_agent.run)
    graph.add_node("agent_risk", risk_agent.run)
    graph.add_node("agent_estimation", estimation_agent.run)
    graph.add_node("agent_jira", jira_agent.run)

    graph.add_edge(START, "agent_supervisor")
    graph.add_conditional_edges(
        "agent_supervisor",
        _route_from_supervisor,
        {
            "requirements": "agent_requirements",
            "documentation": "agent_documentation",
            "impact": "agent_impact",
            "planning": "agent_planning",
            "risk": "agent_risk",
            "estimation": "agent_estimation",
            "jira": "agent_jira",
            "end": END,
        },
    )

    graph.add_edge("agent_requirements", "agent_documentation")
    graph.add_edge("agent_documentation", "agent_impact")
    graph.add_edge("agent_impact", "agent_planning")
    graph.add_edge("agent_planning", "agent_risk")
    graph.add_edge("agent_risk", "agent_estimation")
    graph.add_edge("agent_estimation", "agent_jira")
    graph.add_edge("agent_jira", END)

    return graph.compile(checkpointer=checkpointer or MemorySaver())


def _route_from_supervisor(state: DeliveryState) -> str:
    return state.get("next_agent", "requirements")
