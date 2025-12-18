"""Microsoft Graph API authentication using MSAL."""

import json
import os
from pathlib import Path
from typing import Optional

from msal import PublicClientApplication, SerializableTokenCache
from rich.console import Console

from config import settings

console = Console()

TOKEN_CACHE_FILE = Path("token_cache.json")


class MSAuthManager:
    """Manages Microsoft Graph API authentication for personal accounts."""

    def __init__(self):
        """Initialize the authentication manager."""
        self.client_id = settings.ms_client_id
        self.tenant_id = settings.ms_tenant_id
        self.scopes = settings.ms_scopes
        self.authority = f"https://login.microsoftonline.com/{self.tenant_id}"

        # Initialize token cache
        self.cache = SerializableTokenCache()
        self._load_cache()

        # Initialize MSAL application
        self.app = PublicClientApplication(
            client_id=self.client_id,
            authority=self.authority,
            token_cache=self.cache,
        )

    def _load_cache(self) -> None:
        """Load token cache from file if exists."""
        if TOKEN_CACHE_FILE.exists():
            self.cache.deserialize(TOKEN_CACHE_FILE.read_text())

    def _save_cache(self) -> None:
        """Save token cache to file."""
        if self.cache.has_state_changed:
            TOKEN_CACHE_FILE.write_text(self.cache.serialize())

    def get_access_token(self) -> Optional[str]:
        """
        Get access token, using cached token if available.

        Returns:
            Access token string or None if authentication fails.
        """
        # Try to get token silently from cache
        accounts = self.app.get_accounts()
        if accounts:
            result = self.app.acquire_token_silent(
                scopes=self.scopes, account=accounts[0]
            )
            if result and "access_token" in result:
                self._save_cache()
                return result["access_token"]

        # If no cached token, need interactive login
        return None

    def authenticate_interactive(self) -> Optional[str]:
        """
        Perform interactive authentication (device code flow).

        Returns:
            Access token string or None if authentication fails.
        """
        # Use device code flow for CLI applications
        flow = self.app.initiate_device_flow(scopes=self.scopes)

        if "user_code" not in flow:
            console.print(
                f"[red]Failed to create device flow: {flow.get('error_description', 'Unknown error')}[/red]"
            )
            return None

        console.print("\n[bold yellow]Microsoft Authentication Required[/bold yellow]")
        console.print(f"\n{flow['message']}\n")

        # Wait for user to complete authentication
        result = self.app.acquire_token_by_device_flow(flow)

        if "access_token" in result:
            self._save_cache()
            console.print("[green]Authentication successful![/green]\n")
            return result["access_token"]
        else:
            console.print(
                f"[red]Authentication failed: {result.get('error_description', 'Unknown error')}[/red]"
            )
            return None

    def ensure_authenticated(self) -> str:
        """
        Ensure we have a valid access token, prompting for login if needed.

        Returns:
            Access token string.

        Raises:
            RuntimeError: If authentication fails.
        """
        # Try cached token first
        token = self.get_access_token()
        if token:
            return token

        # Need interactive login
        token = self.authenticate_interactive()
        if not token:
            raise RuntimeError("Failed to authenticate with Microsoft Graph API")

        return token

    def logout(self) -> None:
        """Clear cached tokens and log out."""
        if TOKEN_CACHE_FILE.exists():
            TOKEN_CACHE_FILE.unlink()
        self.cache = SerializableTokenCache()
        console.print("[yellow]Logged out from Microsoft account[/yellow]")
