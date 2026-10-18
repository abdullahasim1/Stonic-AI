"""
GitHub Integration Service
Repos, issues, PRs, commits, actions.
"""
import os
import httpx
from typing import Dict, List, Optional
from services.base_integration import BaseIntegration


class GitHubIntegration(BaseIntegration):
    """GitHub API integration — repos, issues, PRs, actions."""

    _credential_attrs = ("token",)
    _credential_label = "token_set"


    def __init__(self):
        self.token = os.getenv("GITHUB_TOKEN", os.getenv("GH_TOKEN", ""))
        self.base_url = "https://api.github.com"


    def _headers(self) -> Dict:
        return {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }

    async def get_user(self) -> Dict:
        """Get authenticated user info."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/user", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "user": {
                    "login": data.get("login"),
                    "name": data.get("name"),
                    "email": data.get("email"),
                    "public_repos": data.get("public_repos"),
                    "followers": data.get("followers"),
                    "following": data.get("following"),
                }}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_repos(self, sort: str = "updated", per_page: int = 10) -> Dict:
        """List user repositories."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/user/repos",
                    params={"sort": sort, "per_page": per_page, "direction": "desc"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                repos = [{"name": r.get("name"), "full_name": r.get("full_name"), "description": r.get("description"),
                          "language": r.get("language"), "stars": r.get("stargazers_count"),
                          "forks": r.get("forks_count"), "private": r.get("private"),
                          "updated_at": r.get("updated_at"), "url": r.get("html_url")}
                         for r in data]
                return {"success": True, "repos": repos}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_repo(self, full_name: str) -> Dict:
        """Get repo details."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/repos/{full_name}", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "repo": {
                    "name": data.get("name"), "full_name": data.get("full_name"),
                    "description": data.get("description"), "language": data.get("language"),
                    "stars": data.get("stargazers_count"), "forks": data.get("forks_count"),
                    "open_issues": data.get("open_issues_count"), "private": data.get("private"),
                    "default_branch": data.get("default_branch"), "url": data.get("html_url"),
                }}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_issues(self, repo: str, state: str = "open", per_page: int = 10) -> Dict:
        """List issues in a repo."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/repos/{repo}/issues",
                    params={"state": state, "per_page": per_page, "sort": "updated"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                issues = [{"number": i.get("number"), "title": i.get("title"),
                           "state": i.get("state"), "labels": [l.get("name") for l in i.get("labels", [])],
                           "assignee": i.get("assignee", {}).get("login") if i.get("assignee") else None,
                           "created_at": i.get("created_at"), "url": i.get("html_url")}
                          for i in data if "pull_request" not in i]
                return {"success": True, "issues": issues}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def create_issue(self, repo: str, title: str, body: str = "", labels: List[str] = None) -> Dict:
        """Create an issue."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        payload = {"title": title, "body": body}
        if labels:
            payload["labels"] = labels

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(f"{self.base_url}/repos/{repo}/issues", json=payload, headers=self._headers())
                data = res.json()

            if res.status_code == 201:
                return {"success": True, "number": data.get("number"), "url": data.get("html_url")}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_pulls(self, repo: str, state: str = "open", per_page: int = 10) -> Dict:
        """List pull requests."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/repos/{repo}/pulls",
                    params={"state": state, "per_page": per_page, "sort": "updated"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                pulls = [{"number": p.get("number"), "title": p.get("title"),
                          "state": p.get("state"), "user": p.get("user", {}).get("login"),
                          "created_at": p.get("created_at"), "url": p.get("html_url"),
                          "merged": p.get("merged", False)}
                         for p in data]
                return {"success": True, "pulls": pulls}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_commits(self, repo: str, per_page: int = 10) -> Dict:
        """Get recent commits."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/repos/{repo}/commits",
                    params={"per_page": per_page},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                commits = [{"sha": c.get("sha", "")[:7],
                            "message": c.get("commit", {}).get("message", "").split("\n")[0],
                            "author": c.get("commit", {}).get("author", {}).get("name", ""),
                            "date": c.get("commit", {}).get("author", {}).get("date", ""),
                            "url": c.get("html_url")}
                           for c in data]
                return {"success": True, "commits": commits}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_actions(self, repo: str, per_page: int = 5) -> Dict:
        """Get recent GitHub Actions workflow runs."""
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/repos/{repo}/actions/runs",
                    params={"per_page": per_page},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                runs = [{"id": r.get("id"), "name": r.get("name"),
                         "status": r.get("status"), "conclusion": r.get("conclusion"),
                         "created_at": r.get("created_at"), "url": r.get("html_url")}
                        for r in data.get("workflow_runs", [])]
                return {"success": True, "runs": runs}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def create_pull_request(
        self, repo: str, branch: str, file_path: str, content: str,
        title: str, body: str = "", base: str = "main",
        labels: Optional[List[str]] = None,
    ) -> Dict:
        """Branch → commit file → open PR (Contents + Pulls APIs).

        Supports updating an existing file (fetches its blob sha) and applying
        issue labels (e.g. ["self-evolved"]) after the PR is opened.
        """
        if not self.is_configured:
            return {"success": False, "error": "GitHub token not configured"}
        import base64 as _b64
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                # resolve default base branch if needed
                if not base:
                    r = await client.get(f"{self.base_url}/repos/{repo}", headers=self._headers())
                    base = (r.json() or {}).get("default_branch", "main")

                r = await client.get(f"{self.base_url}/repos/{repo}/git/ref/heads/{base}", headers=self._headers())
                if r.status_code != 200:
                    return {"success": False, "error": f"Base branch not found: {base}"}
                base_sha = r.json()["object"]["sha"]

                r = await client.post(
                    f"{self.base_url}/repos/{repo}/git/refs",
                    json={"ref": f"refs/heads/{branch}", "sha": base_sha},
                    headers=self._headers(),
                )
                if r.status_code not in (201, 222):  # 222 = already exists
                    return {"success": False, "error": f"Create branch failed: {r.text[:200]}"}

                # If the file already exists on base, include its sha so the
                # Contents API updates it instead of rejecting the commit.
                put_body = {
                    "message": title,
                    "content": _b64.b64encode(content.encode()).decode(),
                    "branch": branch,
                }
                r = await client.get(
                    f"{self.base_url}/repos/{repo}/contents/{file_path}",
                    params={"ref": base},
                    headers=self._headers(),
                )
                if r.status_code == 200 and isinstance(r.json(), dict):
                    existing_sha = (r.json() or {}).get("sha")
                    if existing_sha:
                        put_body["sha"] = existing_sha

                r = await client.put(
                    f"{self.base_url}/repos/{repo}/contents/{file_path}",
                    json=put_body,
                    headers=self._headers(),
                )
                if r.status_code not in (200, 201):
                    return {"success": False, "error": f"Commit failed: {r.text[:200]}"}

                r = await client.post(
                    f"{self.base_url}/repos/{repo}/pulls",
                    json={"title": title, "head": branch, "base": base, "body": body},
                    headers=self._headers(),
                )
                if r.status_code == 201:
                    data = r.json()
                    result = {"success": True, "url": data.get("html_url"),
                              "number": data.get("number")}
                    if labels:
                        lr = await client.post(
                            f"{self.base_url}/repos/{repo}/issues/{data.get('number')}/labels",
                            json={"labels": labels},
                            headers=self._headers(),
                        )
                        if lr.status_code not in (200, 201):
                            result["labels_warning"] = f"labels failed: {lr.text[:150]}"
                    return result
                return {"success": False, "error": f"PR failed: {r.text[:200]}"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton
github = GitHubIntegration()
