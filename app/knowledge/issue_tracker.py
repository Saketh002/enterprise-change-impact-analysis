"""In-memory JIRA-like issue tracker backing the JIRA MCP server.

In a production deployment the JIRA MCP server proxies Atlassian's REST API;
this store keeps the identical tool contract runnable offline.
"""
import itertools
import threading
from datetime import datetime, timezone


class IssueTracker:
    def __init__(self, project_key: str = "ECIA") -> None:
        self.project_key = project_key
        self._issues: dict[str, dict] = {}
        self._links: list[dict] = []
        self._counter = itertools.count(1)
        self._lock = threading.Lock()

    def create_issue(
        self,
        summary: str,
        description: str,
        issue_type: str = "Task",
        team: str | None = None,
        acceptance_criteria: list[str] | None = None,
        parent_key: str | None = None,
    ) -> dict:
        with self._lock:
            key = f"{self.project_key}-{next(self._counter)}"
            issue = {
                "key": key,
                "summary": summary,
                "description": description,
                "issue_type": issue_type,
                "team": team,
                "acceptance_criteria": acceptance_criteria or [],
                "parent_key": parent_key,
                "status": "created",
                "url": f"https://jira.internal.example.com/browse/{key}",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self._issues[key] = issue
            return issue

    def update_issue(self, key: str, fields: dict) -> dict:
        with self._lock:
            if key not in self._issues:
                raise KeyError(f"Issue {key} does not exist")
            self._issues[key].update(fields)
            self._issues[key]["status"] = fields.get("status", "updated")
            return self._issues[key]

    def link_issues(self, inward_key: str, outward_key: str, link_type: str = "relates to") -> dict:
        with self._lock:
            for key in (inward_key, outward_key):
                if key not in self._issues:
                    raise KeyError(f"Issue {key} does not exist")
            link = {"inward": inward_key, "outward": outward_key, "type": link_type}
            self._links.append(link)
            return link

    def get_issue(self, key: str) -> dict:
        issue = self._issues.get(key)
        if issue is None:
            raise KeyError(f"Issue {key} does not exist")
        links = [link for link in self._links if key in (link["inward"], link["outward"])]
        return {**issue, "links": links}

    def list_issues(self) -> list[dict]:
        return list(self._issues.values())


tracker = IssueTracker()
