"""
get_photos.py (original script, fully commented)

This file preserves the original "single script" layout, but with fixes and
line-by-line commentary. The repository also includes a packaged version
(`python -m upc_image_downloader`) that is easier to install and run.

Key fixes compared to the original upload:
- The lookup URL now uses an f-string so `{upc}` is replaced properly.
- Removed unused imports (sys, BeautifulSoup).
- Added missing API key/header support in a backwards-compatible way.
- Added timeouts and `raise_for_status()` to fail fast on HTTP errors.
- More defensive JSON parsing.
"""

from __future__ import annotations

import os
import time
from io import BytesIO
from typing import Optional

import requests
from PIL import Image

# Optional: if you have a paid UPCitemdb plan, store credentials in environment variables.
# For the trial endpoint, you usually do NOT need these.
UPCITEMDB_USER_KEY = os.getenv("UPCITEMDB_USER_KEY") or None
UPCITEMDB_KEY_TYPE = os.getenv("UPCITEMDB_KEY_TYPE") or None

# This is the same trial endpoint pattern used by the original code:
# https://api.upcitemdb.com/prod/trial/lookup?upc=<UPC>
UPCITEMDB_BASE_URL = os.getenv("UPCITEMDB_BASE_URL", "https://api.upcitemdb.com/prod/trial/lookup")

# A browser-like UA reduces the chance of being blocked by image hosts.
USER_AGENT = os.getenv(
    "HTTP_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:97.0) Gecko/20100101 Firefox/97.0",
)


def get_upcitemdb_product(upc: str, *, timeout_seconds: int = 30) -> Optional[dict]:
    """
    Query UPCitemdb for product information.

    Args:
        upc: UPC/GTIN/EAN value as a string.
        timeout_seconds: HTTP timeout for the API request.

    Returns:
        The first item dict when the API returns code == 'OK', otherwise None.
    """
    # FIX: the original script used a normal string:
    #   'https://api.upcitemdb.com/prod/trial/lookup?upc={upc}'
    # That leaves `{upc}` literally in the URL.
    # Here we build the URL correctly.
    url = f"{UPCITEMDB_BASE_URL}?upc={upc}"

    # Basic request headers. "Accept: application/json" is polite, but optional.
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }

    # Paid plan headers (optional). For the free trial endpoint these can be omitted.
    if UPCITEMDB_USER_KEY:
        headers["user_key"] = UPCITEMDB_USER_KEY
    if UPCITEMDB_KEY_TYPE:
        headers["key_type"] = UPCITEMDB_KEY_TYPE

    # Make the request.
    response = requests.get(url, headers=headers, timeout=timeout_seconds)

    # Raise an exception for HTTP 4xx/5xx so callers can handle failures cleanly.
    response.raise_for_status()

    # Decode JSON into a Python dict.
    product_data = response.json()

    # UPCitemdb sets "code" to "OK" when it found at least one match.
    if product_data.get("code") == "OK":
        items = product_data.get("items") or []
        if items:
            return items[0]

    # Return None when no product was found or response was not OK.
    return None


def download_images(
    image_urls: list[str],
    folder: str,
    *,
    max_images: int = 10,
    min_width: int = 500,
    min_height: int = 500,
    delay_seconds: float = 7.0,
    timeout_seconds: int = 30,
) -> int:
    """
    Download images from the provided URLs and save them to disk.

    Images are filtered by minimum width/height.

    Args:
        image_urls: List of image URLs returned from UPCitemdb.
        folder: Folder where images should be saved.
        max_images: Stop after this many successful downloads.
        min_width: Minimum width (pixels) for saving.
        min_height: Minimum height (pixels) for saving.
        delay_seconds: Sleep between attempts to reduce rate limiting / host blocks.
        timeout_seconds: HTTP timeout for each image request.

    Returns:
        Number of images successfully downloaded and saved.
    """
    # Create the output folder if it doesn't exist already.
    os.makedirs(folder, exist_ok=True)

    downloaded_images = 0

    # Iterate over URLs. We keep the original "image_{index}.jpg" style naming.
    for index, url in enumerate(image_urls):
        # Stop once we've saved enough images.
        if downloaded_images >= max_images:
            break

        try:
            # Fetch image bytes.
            response = requests.get(url, timeout=timeout_seconds)
            response.raise_for_status()

            # Load the image into Pillow so we can check dimensions.
            img = Image.open(BytesIO(response.content))
            img.load()  # force decoding so corrupt images fail here

            # Only save images that meet minimum size requirements.
            if img.width >= min_width and img.height >= min_height:
                # Write the raw bytes to disk.
                # Note: this always uses .jpg, even if the source is png/webp.
                # The packaged version of this repo keeps the original extension.
                output_path = os.path.join(folder, f"image_{index}.jpg")
                with open(output_path, "wb") as img_file:
                    img_file.write(response.content)

                downloaded_images += 1

        except Exception as exc:
            # Print error and continue to the next URL instead of failing the whole run.
            print(f"Error downloading image {url}: {exc}")
            continue

        # Polite delay between requests.
        if delay_seconds > 0:
            time.sleep(delay_seconds)

    return downloaded_images


def main() -> None:
    """
    Interactive script entry point (matches the original UX).

    This prompts for:
    - UPC
    - Base output folder (optional, uses a Windows default path when blank)
    """
    upc = input("Enter the UPC: ").strip()

    # Same default folder used in the uploaded script.
    default_folder = r"C:\Users\paul\OneDrive\Kell Sales\Images\New - Unlisted"

    folder = input(f"Enter the base folder path to save images (default: {default_folder}): ").strip()
    if not folder:
        folder = default_folder

    # Save into a per-UPC subfolder.
    folder = os.path.join(folder, upc)

    product_data = get_upcitemdb_product(upc)

    if product_data:
        # The API response includes an "images" list containing URLs.
        image_urls = product_data.get("images") or []
        count = download_images(image_urls, folder)
        print(f"Downloaded {count} images into: {folder}")
    else:
        print("No product found for the given UPC.")


if __name__ == "__main__":
    main()
