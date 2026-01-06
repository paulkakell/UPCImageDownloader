"""
Image downloading utilities.

This module focuses on:
- Fetching images from URLs
- Filtering by minimum dimensions
- Writing files to disk with deterministic names

It does *not* know anything about UPCs or APIs. That separation keeps the code
easy to understand and easier to reuse.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from io import BytesIO
from typing import Iterable, Optional

import requests
from PIL import Image


@dataclass(frozen=True)
class DownloadResult:
    """
    Summary for a single attempted download.
    """
    url: str
    saved_path: Optional[str]
    skipped_reason: Optional[str]


def _safe_mkdir(path: str) -> None:
    """
    Create a directory (and parents) if missing.

    Equivalent to `mkdir -p`.
    """
    os.makedirs(path, exist_ok=True)


def _choose_extension(img: Image.Image, default_ext: str = ".jpg") -> str:
    """
    Pick a file extension based on the image format reported by Pillow.

    Pillow's `Image.format` is usually 'JPEG', 'PNG', etc.
    """
    fmt = (img.format or "").upper()
    if fmt == "JPEG":
        return ".jpg"
    if fmt == "PNG":
        return ".png"
    if fmt == "WEBP":
        return ".webp"
    return default_ext


def download_images(
    image_urls: Iterable[str],
    output_folder: str,
    *,
    max_images: int = 10,
    min_width: int = 500,
    min_height: int = 500,
    delay_seconds: float = 7.0,
    timeout_seconds: int = 30,
    session: Optional[requests.Session] = None,
) -> list[DownloadResult]:
    """
    Download a set of images, applying a minimum dimension filter.

    Args:
        image_urls: Iterable of image URLs to try.
        output_folder: Folder to write images into.
        max_images: Stop after this many successful downloads.
        min_width: Minimum pixel width required to save.
        min_height: Minimum pixel height required to save.
        delay_seconds: Wait time between attempts, helpful for rate limiting.
        timeout_seconds: HTTP timeout for each image fetch.
        session: Optional requests.Session for connection reuse.

    Returns:
        A list of DownloadResult objects in the same order as attempts.
    """
    _safe_mkdir(output_folder)

    http = session or requests.Session()

    results: list[DownloadResult] = []
    saved_count = 0

    for index, url in enumerate(image_urls):
        if saved_count >= max_images:
            break

        # Skip empty/None-like strings defensively.
        if not url:
            results.append(DownloadResult(url=str(url), saved_path=None, skipped_reason="empty_url"))
            continue

        try:
            resp = http.get(url, timeout=timeout_seconds)
            resp.raise_for_status()

            # Parse the image in memory first so we can inspect dimensions.
            img = Image.open(BytesIO(resp.content))

            # Some image formats are lazy-loaded; force decoding to catch errors early.
            img.load()

            if img.width < min_width or img.height < min_height:
                results.append(
                    DownloadResult(
                        url=url,
                        saved_path=None,
                        skipped_reason=f"too_small_{img.width}x{img.height}",
                    )
                )
            else:
                ext = _choose_extension(img)
                filename = f"image_{index:03d}{ext}"
                path = os.path.join(output_folder, filename)

                # Write raw bytes (not re-encoded) to preserve original quality.
                with open(path, "wb") as f:
                    f.write(resp.content)

                saved_count += 1
                results.append(DownloadResult(url=url, saved_path=path, skipped_reason=None))

        except Exception as exc:
            # Never let one bad URL stop the batch. Record the reason and move on.
            results.append(DownloadResult(url=url, saved_path=None, skipped_reason=f"error:{type(exc).__name__}"))

        # Respect delay between requests to reduce the chance of rate limiting.
        if delay_seconds > 0:
            time.sleep(delay_seconds)

    return results
