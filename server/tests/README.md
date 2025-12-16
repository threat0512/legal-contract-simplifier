Server tests (pytest)
======================

This directory contains pytest tests for server-side code. It's intentionally
small and designed to be extended as the project grows.

Quick start (run tests)
-----------------------

From the repository root (PowerShell):

```powershell
# optional: create and activate a venv
pip install -r server/requirements.txt
pip install pytest
pytest server/tests -q
```

How to create a unit test
-------------------------

1. File location and naming
   - Put server unit tests under `server/tests/`.
   - Name the file `test_<thing>.py`, e.g. `test_pdf_service.py` or `test_utils.py`.

2. Test function names
   - Use `test_` prefix for functions and methods pytest should collect.

3. Use fixtures from `server/tests/conftest.py`
   - Common fixtures available:
     - `dummy_nltk` — minimal tokenizer (no NLTK dependency).
     - `mock_minio_service` — in-memory MinIO-like mock with `put_object/get_object` and `client.presigned_get_object`.
     - `example_pdf_bytes` — small placeholder bytes for fast unit tests.
     - `data_analysis_service` — DataAnalysisService instance wired to the mock MinIO.

4. Simple example
   - Create `server/tests/test_data_analysis_unit.py` with:

```python
def test_is_heading_numbered(data_analysis_service, dummy_nltk):
    assert data_analysis_service._is_heading("1. Introduction", dummy_nltk)

def test_not_heading_sentence(data_analysis_service, dummy_nltk):
    assert not data_analysis_service._is_heading("This is a normal sentence.", dummy_nltk)
```

5. Mocking external services
   - For functions that use `current_app.minio_service` or other Flask globals,
     prefer to test core logic using the `mock_minio_service` fixture or add a
     `flask_app`/`client` fixture (see `conftest.py`) and inject the mock into
     `current_app` before calling code that expects it.

6. Keep tests fast and focused
   - Unit tests should avoid heavy IO. Use the provided mocks and small byte
     fixtures. Reserve real PDF parsing or integration checks for separate
     integration tests.

Useful commands
---------------

- Run a single file:
  `pytest server/tests/test_data_analysis_unit.py -q`
- Run a single test function:
  `pytest server/tests/test_data_analysis_unit.py::test_is_heading_numbered -q`
- Run tests and stop after first failure:
  `pytest -x -q`

Adding tests to CI
------------------
Add `pytest` to your CI job (or reuse existing workflow) so tests run on push/PR.
If you want, I can add or restore a GitHub Actions job that runs `pytest server/tests`.

Notes
-----
- `pytest.ini` at the repo root configures pytest discovery and places `server` on `pythonpath` so tests can import `app.*`.
- If you need a database or full Flask context, add `db` and `flask_app` fixtures to `conftest.py` and keep them scoped appropriately (function/session).

Using the server pre-commit config
---------------------------------

This repository includes a server-scoped pre-commit configuration file named
`.server-pre-commit-config.yml` that runs a small set of hygiene hooks plus a
fast pytest hook that executes only unit tests (skips tests marked with
`@pytest.mark.integration`). The file is intentionally separate so server
checks can be used without changing a top-level config.

To use it locally:

1. Install dependencies (dev tools):

```powershell
pip install pre-commit black ruff pytest
```

2. Install hooks using the server config (explicit path):

```powershell
pre-commit install --config .server-pre-commit-config.yml
```

3. The installed hooks will run automatically on `git commit`. To run the
   pytest hook manually over all files:

```powershell
pre-commit run pytest-fast --all-files --config .server-pre-commit-config.yml
```

Notes:
- The fast pytest hook runs `pytest server/tests -q -m "not integration"`.
- Make sure `pytest` is installed in your dev environment because the config
  uses `language: system` for speed (it runs in your environment). If you
  prefer an isolated venv managed by pre-commit, the hook can be changed to
  `language: python` with `additional_dependencies`.
