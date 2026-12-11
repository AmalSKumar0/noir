from django.conf import settings
from django.contrib.auth import get_user_model
from .identity import IdentityUnavailable, provider_user
import requests

User = get_user_model()

class GithubOAuthService:
    @classmethod
    def authenticate(cls, code: str) -> User:
        session = requests.Session()
        """
        Exchange GitHub's authorization code for an access token,
        fetch the user's profile, and return a Django User.
        """

        # Exchange authorization code for access token
        token_response = requests.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
            },
            headers={
                "Accept": "application/json",
            },
            timeout=10,
        )

        token_response.raise_for_status()

        access_token = token_response.json().get("access_token")

        if not access_token:
            raise IdentityUnavailable()

        auth_headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
        }

        # Fetch profile
        user_response = session.get(
            "https://api.github.com/user",
            headers=auth_headers,
            timeout=10,
        )

        user_response.raise_for_status()

        github_user = user_response.json()

        emails_response = session.get("https://api.github.com/user/emails", headers=auth_headers, timeout=10)
        emails_response.raise_for_status()
        email = next((entry["email"] for entry in emails_response.json()
                      if entry.get("primary") is True and entry.get("verified") is True), None)
        first, _, last = (github_user.get("name") or "").partition(" ")
        return provider_user("github", github_user["id"], email, github_user["login"], first, last)
