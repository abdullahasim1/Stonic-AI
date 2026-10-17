"""
services/base_integration.py
============================
Shared base class for third-party integrations.

Consolidates the near-identical `is_configured` / `get_status` / `to_dict`
boilerplate that was copy-pasted across every bridge/integration service.

Usage:
    class GitHubIntegration(BaseIntegration):
        _credential_attrs = ("token",)
        _credential_label = "token_set"

        def _extra_status(self) -> Dict:
            return {"extra": "..."}   # optional service-specific keys
"""
from typing import Dict


class BaseIntegration:
    """Common configuration/status boilerplate for integrations."""

    # Attribute names on `self` that must all be truthy for the integration
    # to count as configured. Empty tuple = always configured (e.g. no creds).
    _credential_attrs: tuple = ("api_key",)
    # Status-dict key reporting whether the credential is set.
    _credential_label: str = "api_key_set"

    @property
    def is_configured(self) -> bool:
        return all(bool(getattr(self, attr, "")) for attr in self._credential_attrs)

    def _extra_status(self) -> Dict:
        """Service-specific status keys; merged into get_status()."""
        return {}

    def get_status(self) -> Dict:
        status = {
            "configured": self.is_configured,
            self._credential_label: self.is_configured,
        }
        status.update(self._extra_status())
        return status

    def to_dict(self) -> Dict:
        return self.get_status()
