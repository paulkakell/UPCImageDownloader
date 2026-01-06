# UPC Image Downloader (UPCitemdb)

Command-line tool that looks up a product by UPC using UPCitemdb's API and downloads product images that meet minimum size requirements.

## Features

- UPC lookup via UPCitemdb `trial/lookup` endpoint
- Downloads up to N images, with configurable delays to respect rate limits
- Filters by minimum width/height
- Saves into a per-UPC folder under a base directory
- Works on Windows, macOS, and Linux

## Quick start

1. Create and activate a virtual environment (recommended).
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run:

```bash
python -m upc_image_downloader --upc 012345678905 --out "C:\\Images\\New - Unlisted"
```

If you omit `--out`, the script uses the Windows-style default path from your original script (you can change it in `config.py`).

## Configuration

### API endpoint

By default the tool uses:

- `https://api.upcitemdb.com/prod/trial/lookup?upc=...` citeturn0search3turn0search12

If you are on a paid plan, you may need to send `user_key` and `key_type` headers and/or use a non-trial endpoint. The tool supports both patterns via environment variables.

Copy `.env.example` to `.env` and edit as needed (or set variables in your shell):

- `UPCITEMDB_BASE_URL` (default shown above)
- `UPCITEMDB_USER_KEY` (optional)
- `UPCITEMDB_KEY_TYPE` (optional, often `pro` or `dev` depending on your plan)
- `HTTP_USER_AGENT` (optional)

## Examples

Download up to 5 images, require at least 800x800, wait 3 seconds between requests:

```bash
python -m upc_image_downloader --upc 012345678905 --out ./images --max-images 5 --min-width 800 --min-height 800 --delay 3
```

## Notes

- The UPCitemdb trial endpoint is rate-limited and may return `EXCEED_LIMIT` when you hit the cap. citeturn0search13
- Some image URLs may be dead or blocked; the tool skips failures and continues.

## License

MIT. See `LICENSE`.
