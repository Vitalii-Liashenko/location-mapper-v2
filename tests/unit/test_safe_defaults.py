"""The shipped defaults must not expose the databases or send data to third parties."""

import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]


def published_ports() -> list[str]:
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    return re.findall(r'^\s*- "([^"]*:\d+)"$', compose, flags=re.MULTILINE)


@pytest.mark.parametrize("container_port", ["5432", "8000", "8082"])
def test_compose_publishes_ports_on_localhost_only(container_port: str) -> None:
    (port,) = [port for port in published_ports() if port.endswith(f":{container_port}")]

    assert port.startswith("127.0.0.1:")


def test_every_published_port_is_local() -> None:
    assert all(port.startswith("127.0.0.1:") for port in published_ports())


def test_tracing_is_off_in_the_env_example() -> None:
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()

    assert "LANGSMITH_TRACING=false" in lines


def test_database_addresses_match_the_published_ones() -> None:
    # `localhost` tries ::1 first, where nothing is published: Windows loses 2 s per connection
    config = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))

    assert config["db_host"] == "127.0.0.1"
    assert config["chroma_url"].startswith("http://127.0.0.1:")
