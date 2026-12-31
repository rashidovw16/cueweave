# Contributing

Start with a minimal example and expected behavior. Use invented text and opaque IDs only. Never commit private corpora, credentials or generated environments. Keep the runtime dependency-free. Include regression tests for normalization collisions, ranking changes and invalid inputs. Document language-specific trade-offs.

Run the standard tests from the project root.

```sh
python -m unittest discover -s tests -v
```

For the full checks use uv and Gitleaks. Activate the environment after syncing (on Windows use `.venv\Scripts\Activate.ps1`).

```sh
uv sync --locked --only-group checks --no-build
source .venv/bin/activate
ruff check cueweave.py tests
ruff format --check cueweave.py tests
bandit -q cueweave.py
zizmor --offline --persona auditor .github/workflows
uv export --locked --only-group checks -o .venv/dependencies.txt
pip-audit --disable-pip --require-hashes -r .venv/dependencies.txt
gitleaks git --redact .
uv build --wheel --no-build-isolation
```

Dependency installation and advisory checks require network access. Review the diff and scan staged changes with `gitleaks git --staged --redact .` before committing. Submit focused pull requests with test results. Only contribute work you can license under MIT.
