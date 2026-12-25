"""Docker, the settings file and the run script must agree about where everything is, and nothing may be
reachable from another computer."""
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SERVICES = yaml.safe_load((ROOT / "docker" / "docker-compose.yml").read_text())["services"]
CONFIG = (ROOT / "config" / "defaults.yaml").read_text()
RUN_LOCAL = (ROOT / "scripts" / "run_local.sh").read_text()


def _ports(service: str) -> tuple[str, str]:
    published, container = SERVICES[service]["ports"][0].rsplit(":", 1)
    return published.rsplit(":", 1)[1], container


@pytest.mark.parametrize("service", [s for s in SERVICES if SERVICES[s].get("ports")])
def test_nothing_is_published_beyond_this_computer(service):
    assert all(p.startswith("127.0.0.1:") for p in SERVICES[service]["ports"])


@pytest.mark.parametrize("variable,service", [
    ("KOKORO_URL", "kokoro"), ("STT_URL", "stt"), ("OLLAMA_BASE_URL", "ollama")])
def test_addresses_match_the_services(variable, service):
    published, container = _ports(service)
    default = re.search(rf"\${{{variable}:-http://([\w.]+):(\d+)}}", CONFIG)
    assert default.groups() == (service, container), "inside Docker"
    assert re.search(rf"{variable}.*127\.0\.0\.1:(\d+)", RUN_LOCAL).group(1) == published, "from this computer"


def test_the_stores_match_too():
    assert f"CHROMA_PORT={_ports('chroma')[0]}" in RUN_LOCAL
    assert f"@127.0.0.1:{_ports('postgres')[0]}/nova" in RUN_LOCAL
    assert f"CHROMA_PORT:-{_ports('chroma')[1]}" in CONFIG


def test_images_are_pinned():
    for name, service in SERVICES.items():
        image = service.get("image")
        assert image is None or not image.endswith(":latest") and ":" in image, name


def test_every_option_offered_is_read():
    offered = re.findall(r"^#?\s?(\w+)=", (ROOT / "docker" / ".env.example").read_text(), re.M)
    compose = (ROOT / "docker" / "docker-compose.yml").read_text()
    assert offered and all(f"${{{name}:-" in compose for name in offered)
