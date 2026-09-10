"""
Vercel Integration Service
Projects, deployments, domains, environment variables.
"""
import os
import httpx
from typing import Optional, Dict, List


class VercelIntegration:
    """Vercel API — projects, deployments, domains."""

    def __init__(self):
        self.token = os.getenv("VERCEL_TOKEN", "")
        self.base_url = "https://api.vercel.com"

    @property
    def is_configured(self) -> bool:
        return bool(self.token)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "token_set": bool(self.token),
        }

    def _headers(self) -> Dict:
        return {"Authorization": f"Bearer {self.token}"}

    async def get_user(self) -> Dict:
        """Get authenticated user info."""
        if not self.is_configured:
            return {"success": False, "error": "Vercel token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/v2/user", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                user = data.get("user", {})
                return {"success": True, "user": {
                    "name": user.get("name"),
                    "email": user.get("email"),
                    "username": user.get("username"),
                    "bio": user.get("bio"),
                }}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_projects(self, limit: int = 20) -> Dict:
        """List Vercel projects."""
        if not self.is_configured:
            return {"success": False, "error": "Vercel token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/v9/projects",
                    params={"limit": limit},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                projects = [{"id": p.get("id"), "name": p.get("name"),
                             "framework": p.get("framework"),
                             "created": p.get("createdAt"),
                             "updated": p.get("updatedAt"),
                             "link": p.get("link", {}).get("repo") if p.get("link") else None,
                             "latest_deploy": p.get("latestDeployments", [{}])[0].get("url") if p.get("latestDeployments") else None}
                            for p in data.get("projects", [])]
                return {"success": True, "projects": projects}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_project(self, project_id: str) -> Dict:
        """Get project details."""
        if not self.is_configured:
            return {"success": False, "error": "Vercel token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/v9/projects/{project_id}", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "project": {
                    "id": data.get("id"), "name": data.get("name"),
                    "framework": data.get("framework"),
                    "domains": [d.get("name") for d in data.get("targets", {}).get("production", {}).get("alias", [])] if data.get("targets") else [],
                    "env": [{"key": e.get("key"), "type": e.get("type")} for e in data.get("env", [])],
                }}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def list_deployments(self, project_id: str = None, limit: int = 10) -> Dict:
        """List recent deployments."""
        if not self.is_configured:
            return {"success": False, "error": "Vercel token not configured"}

        params = {"limit": limit}
        if project_id:
            params["projectId"] = project_id

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/v6/deploys", params=params, headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                deploys = [{"id": d.get("id"), "name": d.get("name"),
                            "url": d.get("url"), "state": d.get("state"),
                            "created": d.get("createdAt"),
                            "ready": d.get("readyState"),
                            "target": d.get("target", "production")}
                           for d in data.get("deploys", [])]
                return {"success": True, "deployments": deploys}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_deployment(self, deploy_id: str) -> Dict:
        """Get deployment details."""
        if not self.is_configured:
            return {"success": False, "error": "Vercel token not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/v13/deployments/{deploy_id}", headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "deployment": {
                    "id": data.get("id"), "name": data.get("name"),
                    "url": data.get("url"), "state": data.get("state"),
                    "created": data.get("createdAt"), "ready": data.get("readyState"),
                    "target": data.get("target"),
                    "alias": data.get("alias", []),
                }}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def create_deploy(self, project_id: str, name: str, files: List[Dict] = None) -> Dict:
        """Create a new deployment."""
        if not self.is_configured:
            return {"success": False, "error": "Vercel token not configured"}

        payload = {"name": name, "projectSettings": {"framework": "nextjs"}}
        if files:
            payload["files"] = files

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                res = await client.post(f"{self.base_url}/v13/deployments", json=payload, headers=self._headers())
                data = res.json()

            if res.status_code == 200 or res.status_code == 201:
                return {"success": True, "deploy_id": data.get("id"), "url": data.get("url")}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}


vercel = VercelIntegration()
