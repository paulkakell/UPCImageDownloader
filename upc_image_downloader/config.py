"""
Configuration and environment loading.

The goal is to keep "what can be configured" in one place, and keep the rest of
the code focused on doing work.

This module:
- Loads environment variables from a local .env file if present.
- Exposes a small set of constants used by the rest of the application.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv

# Load .env if it exists. This is safe even when the file is missing.
load_dotenv()

# UPCitemdb endpoint base. We will append `?upc=<code>` in the client.
#
# Default points at the *trial* endpoint used by the original script:
# https://api.upcitemdb.com/prod/trial/lookup?upc=4011200296908
#
# For paid plans, UPCitemdb documentation suggests using different headers and/or
# paths. Rather than hard-coding that, we allow overrides via environment vars.
UPCITEMDB_BASE_URL: str = os.getenv(
    "UPCITEMDB_BASE_URL",
    "https://api.upcitemdb.com/prod/trial/lookup",
)

# Optional authentication headers.
#
# For the free trial endpoint, these are typically not required.
# For paid plans, UPCitemdb docs show `user_key` and `key_type` headers.
UPCITEMDB_USER_KEY: str | None = os.getenv("UPCITEMDB_USER_KEY") or None
UPCITEMDB_KEY_TYPE: str | None = os.getenv("UPCITEMDB_KEY_TYPE") or None

# Default User-Agent. Some hosts block requests without a browser-like UA.
HTTP_USER_AGENT: str = os.getenv(
    "HTTP_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:97.0) Gecko/20100101 Firefox/97.0",
)

# Default base folder used by the original script.
#
# You can change this default to match your environment, or pass --out when running.
DEFAULT_OUTPUT_DIR: str = os.getenv(
    "DEFAULT_OUTPUT_DIR",
    r"C:\Users\paul\OneDrive\Kell Sales\Images\New - Unlisted",
)
