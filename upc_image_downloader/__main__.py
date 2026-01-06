"""
Command line interface entry point.

This keeps user interaction (args, prompts, printing) separate from the core logic.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

import requests

from .client import UpcItemDbClient
from .config import DEFAULT_OUTPUT_DIR
from .downloader import download_images


def _build_parser() -> argparse.ArgumentParser:
    """
    Define all CLI flags in one place.
    """
    p = argparse.ArgumentParser(
        prog="upc-image-downloader",
        description="Look up a UPC using UPCitemdb and download product images.",
    )
    p.add_argument("--upc", help="UPC/GTIN to look up. If omitted, you'll be prompted.", default=None)
    p.add_argument(
        "--out",
        help=f'Base output directory (default: "{DEFAULT_OUTPUT_DIR}")',
        default=None,
    )
    p.add_argument("--max-images", type=int, default=10, help="Maximum number of images to save.")
    p.add_argument("--min-width", type=int, default=500, help="Minimum width (pixels).")
    p.add_argument("--min-height", type=int, default=500, help="Minimum height (pixels).")
    p.add_argument("--delay", type=float, default=7.0, help="Delay between image downloads (seconds).")
    p.add_argument("--timeout", type=int, default=30, help="HTTP timeout (seconds) for API calls and images.")
    return p


def _prompt_if_missing(value: Optional[str], prompt: str) -> str:
    """
    Prompt for a value only when it is missing/blank.
    """
    if value and str(value).strip():
        return str(value).strip()
    return input(prompt).strip()


def main(argv: Optional[list[str]] = None) -> int:
    """
    Main program.

    Returns:
        Process exit code (0 = success).
    """
    args = _build_parser().parse_args(argv)

    upc = _prompt_if_missing(args.upc, "Enter the UPC: ")
    if not upc:
        print("UPC is required.", file=sys.stderr)
        return 2

    base_out = args.out or DEFAULT_OUTPUT_DIR
    base_out = os.path.expanduser(base_out)

    # Save into a per-UPC folder, matching the behavior of the original script.
    out_dir = os.path.join(base_out, upc)

    # Use a single session for both API lookup and image downloads.
    session = requests.Session()

    client = UpcItemDbClient(session=session, timeout_seconds=args.timeout)

    try:
        item = client.lookup(upc)
    except Exception as exc:
        print(f"Lookup failed: {exc}", file=sys.stderr)
        return 1

    if not item:
        print("No product found for the given UPC.")
        return 0

    if not item.images:
        print("Product found, but no images were returned by the API.")
        return 0

    results = download_images(
        item.images,
        out_dir,
        max_images=args.max_images,
        min_width=args.min_width,
        min_height=args.min_height,
        delay_seconds=args.delay,
        timeout_seconds=args.timeout,
        session=session,
    )

    saved = [r for r in results if r.saved_path]
    skipped = [r for r in results if not r.saved_path]

    print(f"Title: {item.title}")
    print(f"Brand: {item.brand}")
    print(f"Output folder: {out_dir}")
    print(f"Saved images: {len(saved)}")
    if skipped:
        print(f"Skipped/failed attempts: {len(skipped)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
