"""Pipeline configuration — loads .env (Foundry endpoint + deployment names)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from this folder first, then the repo root .env / .env.example as fallback values
_here = Path(__file__).resolve().parent
load_dotenv(_here / ".env")
load_dotenv(_here.parent / ".env", override=False)
load_dotenv(_here.parent / ".env.example", override=False)

# Foundry — captured 15 Dec 2026 (see D:\Projects\voice_enabled\foundry_models.md)
FOUNDRY_ENDPOINT = os.getenv(
    "BRD_FOUNDRY_ENDPOINT",
    "https://janil-6591-resource.services.ai.azure.com/openai/v1",
)
EMBEDDINGS_ENDPOINT = os.getenv(
    "BRD_EMBEDDINGS_ENDPOINT",
    "https://janil-6591-resource.services.ai.azure.com/embeddings",
)
CHAT_DEPLOYMENT = os.getenv("AZURE_FOUNDRY_DEPLOYMENT_NAME", "gpt-4o-1")
EMBEDDING_DEPLOYMENT = os.getenv("AZURE_FOUNDRY_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
TOKEN_SCOPE = "https://ai.azure.com/.default"

# Paths
SCHEMA_PATH = _here / "brd_schema.json"
OUTPUT_DIR = _here / "output"
TEMPLATE_PATH = _here / "template" / "BRD_Template.docx"  # Jithin's template drops here
