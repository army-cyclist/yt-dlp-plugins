# Project guide

Personal yt-dlp extractor plugins. Keep `yt_dlp_plugins` a namespace package: do not add `__init__.py` files. Extractor modules must use absolute imports and their extractor class names must end in `IE`.

## Commands

- Install/sync dependencies: `uv sync`
- Run tests: `uv run pytest`
- Format: `uv run ruff format .`
- Lint: `uv run ruff check .`
- Type-check plugins: `uv run ty check yt_dlp_plugins`
- Build distributions: `uv build`
- Verify plugin discovery: `uv run pytest tests/test_plugins.py`
