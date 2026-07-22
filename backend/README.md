# Sanskrita API

Run from the repository root as described in the main [README](../README.md). The API is intentionally a separate installable package so model-serving dependencies do not leak into the web client.

Useful commands:

```powershell
pip install -e ".[dev,model]" # use ".[dev]" for offline demo tests
pytest
ruff check .
uvicorn app.main:app --reload
```
