"""Probe the v7 agent's text Responses endpoint — find working api-version."""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

AGENT = "voice-to-requirements-agent"
BASE = (
    "https://janil-6591-resource.services.ai.azure.com/api/projects/"
    f"janil-6591/agents/{AGENT}/endpoint/protocols/openai"
)

token = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")

VERSIONS = [
    "2025-05-01", "2025-06-01", "2025-04-01-preview", "2025-09-01",
    "2025-03-01-preview", "2025-01-01-preview", "v1", "2024-10-21",
]

for ver in VERSIONS:
    for suffix in ("", "/v1"):
        try:
            client = OpenAI(
                base_url=BASE + suffix,
                api_key=token,
                default_query={"api-version": ver},
            )
            resp = client.responses.create(model=AGENT, input="Hello, are you there?")
            print(f"OK   api-version={ver} suffix={suffix or '(none)'}")
            print("     reply:", (resp.output_text or "").replace("\n", " ")[:250])
            sys.exit(0)
        except Exception as exc:
            msg = str(exc)
            kind = "400-param" if "api-version" in msg else msg[:150]
            print(f"FAIL api-version={ver} suffix={suffix or '(none)'}: {kind}")

sys.exit(1)
