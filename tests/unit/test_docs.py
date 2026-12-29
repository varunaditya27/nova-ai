"""The documents that can be checked against the code are."""
import re
from pathlib import Path

from api import main

ROOT = Path(__file__).resolve().parents[2]


def test_the_api_reference_lists_every_route():
    text = (ROOT / "docs" / "API_REFERENCE.md").read_text()
    documented = set(re.findall(r"`((?:GET|POST|PUT|PATCH|DELETE) /[^`]*)`", text))
    paths = main.create_app().openapi()["paths"]
    real = {f"{method.upper()} {path}" for path, methods in paths.items() for method in methods}
    assert real <= documented, real - documented
    assert documented <= real, documented - real


def test_every_job_is_described():
    from background.jobs import JOBS
    text = (ROOT / "docs" / "NOVA_AI_MASTER_ARCHITECTURE.md").read_text()
    assert all(f"`{name}`" in text for name in JOBS)


def test_links_between_documents_lead_somewhere():
    for page in [ROOT / "README.md", ROOT / "CLAUDE.md", *(ROOT / "docs").glob("*.md"), *(ROOT / "frontend").glob("*.md")]:
        for link in re.findall(r"\]\((?!http|#|mailto)([^)#\s]+)", page.read_text()):
            assert (page.parent / link).exists(), f"{page.name}: {link}"


def test_files_the_documents_name_exist():
    names = {f.name for d in ("api", "backend", "infra", "background", "evals", "migrations", "tests", "config", "scripts", "docs",
                              "docker", "film", "frontend/app", "frontend/lib", "frontend/components", "frontend/e2e")
             for f in (ROOT / d).rglob("*") if "node_modules" not in f.parts}
    expected = {"local.yaml", "layer-N-architecture.md"}                  # one they may make, and a pattern
    for page in [ROOT / "README.md", ROOT / "CLAUDE.md", *(ROOT / "docs").glob("*.md"), *(ROOT / "frontend").glob("*.md")]:
        for path in re.findall(r"`([\w./\-]+\.(?:py|tsx?|css|ya?ml|sh|svg))`", page.read_text()):
            assert path.rsplit("/", 1)[-1] in names | expected, f"{page.name}: {path}"
