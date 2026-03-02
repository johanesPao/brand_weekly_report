import os
from dotenv import load_dotenv
from infisical_sdk import InfisicalSDKClient


def load_secrets() -> None:
    """Read secrets from Infisical server and load to environment variables."""
    try:
        # Read .env and load to os.environ
        load_dotenv()

        # Boot up Client
        client = InfisicalSDKClient(host=os.environ.get("INF_HOST"))

        # Authenticate
        client.auth.universal_auth.login(
            client_id=os.environ.get("INF_CLIENT_ID"),
            client_secret=os.environ.get("INF_CLIENT_SECRET"),
        )

        # List secrets and load to environment
        secrets_response = client.secrets.list_secrets(
            project_id=os.environ.get("INF_PROJECT_ID"),
            environment_slug=os.environ.get("INF_SLUG"),
            secret_path="/",
            expand_secret_references=True,
            view_secret_value=True,
        )

        for secret in secrets_response.secrets:
            os.environ[secret.secretKey] = secret.secretValue
    except Exception as e:
        print(f"Error loading secrets: {e}")
