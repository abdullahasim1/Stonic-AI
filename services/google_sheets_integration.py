"""
Google Sheets Integration Service
Read/write spreadsheets, cells, sheets.
"""
import os
import httpx
from typing import Optional, Dict, List, Any


class GoogleSheetsIntegration:
    """Google Sheets API — read, write, append, create sheets."""

    def __init__(self):
        self.api_key = os.getenv("GOOGLE_SHEETS_API_KEY", "")
        self.service_account_json = os.getenv("GOOGLE_SHEETS_SERVICE_ACCOUNT", "")
        self.base_url = "https://sheets.googleapis.com/v4/spreadsheets"

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def get_status(self) -> Dict:
        return {
            "configured": self.is_configured,
            "api_key_set": bool(self.api_key),
            "service_account_set": bool(self.service_account_json),
        }

    def _headers(self) -> Dict:
        return {"Authorization": f"Bearer {self.api_key}"}

    async def get_spreadsheet(self, spreadsheet_id: str) -> Dict:
        """Get spreadsheet metadata."""
        if not self.is_configured:
            return {"success": False, "error": "Google Sheets API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{spreadsheet_id}",
                    params={"fields": "properties,title,sheets.properties"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                props = data.get("properties", {})
                sheets = [s.get("properties", {}) for s in data.get("sheets", [])]
                return {"success": True, "spreadsheet": {
                    "title": props.get("title"),
                    "id": data.get("spreadsheetId"),
                    "sheets": [{"title": s.get("title"), "id": s.get("sheetId"),
                                "rows": s.get("gridProperties", {}).get("rowCount"),
                                "cols": s.get("gridProperties", {}).get("columnCount")}
                               for s in sheets]
                }}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def read_range(self, spreadsheet_id: str, range_str: str) -> Dict:
        """Read a range of cells."""
        if not self.is_configured:
            return {"success": False, "error": "Google Sheets API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.get(
                    f"{self.base_url}/{spreadsheet_id}/values/{range_str}",
                    params={"valueRenderOption": "UNFORMATTED_VALUE"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                values = data.get("values", [])
                return {"success": True, "values": values, "range": data.get("range", range_str)}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def write_range(self, spreadsheet_id: str, range_str: str, values: List[List]) -> Dict:
        """Write values to a range."""
        if not self.is_configured:
            return {"success": False, "error": "Google Sheets API key not configured"}

        payload = {"values": values}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.put(
                    f"{self.base_url}/{spreadsheet_id}/values/{range_str}",
                    json=payload,
                    params={"valueInputOption": "USER_ENTERED"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "updated_cells": data.get("updatedCells", 0)}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def append_rows(self, spreadsheet_id: str, range_str: str, values: List[List]) -> Dict:
        """Append rows to a sheet."""
        if not self.is_configured:
            return {"success": False, "error": "Google Sheets API key not configured"}

        payload = {"values": values}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(
                    f"{self.base_url}/{spreadsheet_id}/values/{range_str}:append",
                    json=payload,
                    params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
                    headers=self._headers()
                )
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "updates": data.get("updates", {})}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def clear_range(self, spreadsheet_id: str, range_str: str) -> Dict:
        """Clear a range of cells."""
        if not self.is_configured:
            return {"success": False, "error": "Google Sheets API key not configured"}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(
                    f"{self.base_url}/{spreadsheet_id}/values/{range_str}:clear",
                    headers=self._headers()
                )

            if res.status_code == 200:
                return {"success": True}
            else:
                return {"success": False, "error": "Clear failed"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def create_spreadsheet(self, title: str) -> Dict:
        """Create a new spreadsheet."""
        if not self.is_configured:
            return {"success": False, "error": "Google Sheets API key not configured"}

        payload = {"properties": {"title": title}}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                res = await client.post(self.base_url, json=payload, headers=self._headers())
                data = res.json()

            if res.status_code == 200:
                return {"success": True, "spreadsheet_id": data.get("spreadsheetId"),
                        "url": data.get("spreadsheetUrl"), "title": title}
            else:
                return {"success": False, "error": data.get("error", {}).get("message", "Unknown error")}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton
google_sheets = GoogleSheetsIntegration()
