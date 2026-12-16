from typing import Any

import tools.scout_client as scout
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class ScoutProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        api_key = (credentials.get("api_key") or "").strip()
        if not api_key:
            raise ToolProviderCredentialValidationError("Enter a 3GPP Scout API key.")
        try:
            scout.check_api_key(api_key)
        except scout.ScoutError as exc:
            raise ToolProviderCredentialValidationError(str(exc)) from None
