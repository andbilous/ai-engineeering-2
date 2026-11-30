"""TODO 7: Dockerfile, compose, CI. Checks only that the files exist and are wired; run them yourself."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # product-describer/


def test_dockerfile_exists():
    assert (ROOT / "backend" / "Dockerfile").exists(), "створіть backend/Dockerfile"


def test_compose_has_api_service():
    text = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    assert "build:" in text, "додайте в compose.yaml сервіс api з build: ./backend"


def test_ci_runs_pytest():
    workflows = list((ROOT / ".github" / "workflows").glob("*.y*ml"))
    assert workflows, "створіть .github/workflows/test.yml (у корені вашого репозиторію)"
    assert any("pytest" in w.read_text(encoding="utf-8") for w in workflows), "workflow має запускати pytest"
