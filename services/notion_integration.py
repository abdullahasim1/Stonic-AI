"""
Notion Integration Service
Read/write pages, databases, blocks, search.
"""
import os
import json
import httpx
from typing import Optional, Dict, List, Any


class NotionIntegration:
    """Notion API integration — pages, databases, blocks."""

    def __init__(self):
        self.api_key = os.getenv("NOTION_API_KEY", os.getenv("NOTION_TOKEN", ""))
        self.base_url = "https://api.notion.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "api_key_set": bool(self.api_key),
        }

    async def search(self, query: str, filter_type: str = "", page_size: int = 10) -> Dict:
        """Search Notion pages and databases."""
        if not self.is_configured:
            return {"success": False, "error": "Notion API key not configured"}

        payload = {"query": query, "page_size": page_size}
        if filter_type:
            payload["filter"] = {"value": filter_type, "property": "object"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(f"{self.base_url}/search", json=payload, headers=self.headers)
                data = res.json()

            if res.status_code == 200:
                results = []
                for item in data.get("results", []):
                    obj_type = item.get("object", "")
                    title = ""
                    if obj_type == "page":
                        props = item.get("properties", {})
                        for prop in props.values():
                            if prop.get("type") == "title":
                                title = "".join(t.get("plain_text", "") for t in prop.get("title", []))
                                break
                    elif obj_type == "database":
                        title = "".join(t.get("plain_text", "") for t in item.get("title", []))

                    results.append({
                        "id": item.get("id", ""),
                        "type": obj_type,
                        "title": title or "Untitled",
                        "url": item.get("url", ""),
                        "created": item.get("created_time", ""),
                        "last_edited": item.get("last_edited_time", ""),
                    })
                return {"success": True, "results": results, "has_more": data.get("has_more", False)}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_page(self, page_id: str) -> Dict:
        """Get page content."""
        if not self.is_configured:
            return {"success": False, "error": "Notion API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/pages/{page_id}", headers=self.headers)
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "page": self._parse_page(data)}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_page_content(self, page_id: str) -> Dict:
        """Get page blocks (content)."""
        if not self.is_configured:
            return {"success": False, "error": "Notion API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(f"{self.base_url}/blocks/{page_id}/children", headers=self.headers)
                data = res.json()

            if res.status_code == 200:
                blocks = [self._parse_block(b) for b in data.get("results", [])]
                return {"success": True, "blocks": blocks, "has_more": data.get("has_more", False)}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def create_page(self, parent_db_id: str, title: str, properties: Dict = None) -> Dict:
        """Create a new page in a database."""
        if not self.is_configured:
            return {"success": False, "error": "Notion API key not configured"}

        page_properties = {
            "title": {"title": [{"text": {"content": title}}]}
        }
        if properties:
            page_properties.update(properties)

        payload = {
            "parent": {"database_id": parent_db_id},
            "properties": page_properties
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(f"{self.base_url}/pages", json=payload, headers=self.headers)
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "page_id": data.get("id", ""), "url": data.get("url", "")}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def update_page(self, page_id: str, properties: Dict) -> Dict:
        """Update page properties."""
        if not self.is_configured:
            return {"success": False, "error": "Notion API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.patch(f"{self.base_url}/pages/{page_id}", json={"properties": properties}, headers=self.headers)
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "page_id": data.get("id", "")}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def append_blocks(self, page_id: str, blocks: List[Dict]) -> Dict:
        """Append blocks to a page."""
        if not self.is_configured:
            return {"success": False, "error": "Notion API key not configured"}

        payload = {"children": blocks}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.patch(f"{self.base_url}/blocks/{page_id}/children", json=payload, headers=self.headers)
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "blocks_added": len(blocks)}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def query_database(self, database_id: str, filter_obj: Dict = None, sorts: List = None, page_size: int = 10) -> Dict:
        """Query a Notion database."""
        if not self.is_configured:
            return {"success": False, "error": "Notion API key not configured"}

        payload = {"page_size": page_size}
        if filter_obj:
            payload["filter"] = filter_obj
        if sorts:
            payload["sorts"] = sorts

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(f"{self.base_url}/databases/{database_id}/query", json=payload, headers=self.headers)
                data = res.json()

            if res.status_code == 200:
                rows = []
                for page in data.get("results", []):
                    row = {"id": page.get("id", ""), "properties": {}}
                    for name, prop in page.get("properties", {}).items():
                        prop_type = prop.get("type", "")
                        if prop_type == "title":
                            row["properties"][name] = "".join(t.get("plain_text", "") for t in prop.get("title", []))
                        elif prop_type == "rich_text":
                            row["properties"][name] = "".join(t.get("plain_text", "") for t in prop.get("rich_text", []))
                        elif prop_type == "number":
                            row["properties"][name] = prop.get("number")
                        elif prop_type == "select":
                            row["properties"][name] = prop.get("select", {}).get("name", "")
                        elif prop_type == "multi_select":
                            row["properties"][name] = [s.get("name", "") for s in prop.get("multi_select", [])]
                        elif prop_type == "checkbox":
                            row["properties"][name] = prop.get("checkbox", False)
                        elif prop_type == "date":
                            row["properties"][name] = prop.get("date", {})
                        elif prop_type == "status":
                            row["properties"][name] = prop.get("status", {}).get("name", "")
                        else:
                            row["properties"][name] = str(prop.get(prop_type, ""))
                    rows.append(row)
                return {"success": True, "rows": rows, "has_more": data.get("has_more", False)}
            else:
                return {"success": False, "error": data.get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _parse_page(self, data: Dict) -> Dict:
        title = ""
        for prop in data.get("properties", {}).values():
            if prop.get("type") == "title":
                title = "".join(t.get("plain_text", "") for t in prop.get("title", []))
                break
        return {"id": data.get("id", ""), "title": title, "url": data.get("url", "")}

    def _parse_block(self, block: Dict) -> Dict:
        btype = block.get("type", "")
        content = ""
        if btype in ("paragraph", "heading_1", "heading_2", "heading_3"):
            content = "".join(t.get("plain_text", "") for t in block.get(btype, {}).get("rich_text", []))
        elif btype == "bulleted_list_item":
            content = "".join(t.get("plain_text", "") for t in block.get(btype, {}).get("rich_text", []))
        elif btype == "numbered_list_item":
            content = "".join(t.get("plain_text", "") for t in block.get(btype, {}).get("rich_text", []))
        elif btype == "to_do":
            content = "".join(t.get("plain_text", "") for t in block.get(btype, {}).get("rich_text", []))
        elif btype == "code":
            content = "".join(t.get("plain_text", "") for t in block.get(btype, {}).get("rich_text", []))
        elif btype == "callout":
            content = "".join(t.get("plain_text", "") for t in block.get(btype, {}).get("rich_text", []))
        elif btype == "divider":
            content = "---"
        return {"type": btype, "content": content, "id": block.get("id", "")}


# Singleton
notion_integration = NotionIntegration()
