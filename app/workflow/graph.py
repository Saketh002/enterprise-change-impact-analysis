"""LangGraph delivery-planning workflow.

Topology::

    START ─▶ supervisor ──(invalid)──▶ END
                │
                ▼
           requirements
              ╱      ╲              (parallel fan-out)
    documentation   impact
              ╲      ╱              (fan-in)
             planning
              ╱      ╲              (parallel fan-out)
            risk   estimation
              ╲      ╱              (fan-in)
         supervisor_review ──(no tickets needed)──▶ END
                │
                ▼
              jira ─▶ END

MCP-dependent nodes carry a RetryPolicy; the supervisor handles routing via
conditional edges; checkpointing persists every superstep.
"""
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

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
    checkpointer: BaseCheckpointSaver | None = None,
    retry_attempts: int = 3,
) -> Any:
    retry = RetryPolicy(max_attempts=retry_attempts)
    graph = StateGraph(DeliveryState)

    graph.add_node("agent_supervisor", supervisor.run)
    graph.add_node("agent_requirements", requirement_agent.run)
    graph.add_node("agent_documentation", documentation_agent.run, retry=retry)
    graph.add_node("agent_impact", impact_agent.run, retry=retry)
    graph.add_node("agent_planning", planning_agent.run)
    graph.add_node("agent_risk", risk_agent.run)
    graph.add_node("agent_estimation", estimation_agent.run)
    graph.add_node("agent_supervisor_review", supervisor.review)
    graph.add_node("agent_jira", jira_agent.run, retry=retry)

    graph.add_edge(START, "agent_supervisor")
    graph.add_conditional_edges(
        "agent_supervisor",
        _route,
        {"requirements": "agent_requirements", "end": END},
    )

    # Parallel branch 1: documentation retrieval ∥ impact analysis
    graph.add_edge("agent_requirements", "agent_documentation")
    graph.add_edge("agent_requirements", "agent_impact")
    graph.add_edge(["agent_documentation", "agent_impact"], "agent_planning")

    # Parallel branch 2: risk assessment ∥ estimation
    graph.add_edge("agent_planning", "agent_risk")
    graph.add_edge("agent_planning", "agent_estimation")
    graph.add_edge(["agent_risk", "agent_estimation"], "agent_supervisor_review")

    graph.add_conditional_edges(
        "agent_supervisor_review",
        _route,
        {"jira": "agent_jira", "end": END},
    )
    graph.add_edge("agent_jira", END)

    return graph.compile(checkpointer=checkpointer or MemorySaver())


def _route(state: DeliveryState) -> str:
    return state.get("next_agent", "end")
