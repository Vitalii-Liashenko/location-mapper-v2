from typing import Any

import pytest
from compare_baseline import differences


def body(*matches: tuple[int, float]) -> dict[str, Any]:
    return {"matches": [{"cityId": i, "confidence": c} for i, c in matches]}


@pytest.mark.parametrize(
    ("java", "python"),
    [
        ((200, body((1, 0.9), (2, 0.5))), (200, body((2, 0.5), (1, 0.95)))),
        ((400, {"timestamp": "x"}), (400, {"error": "Bad Request"})),
    ],
)
def test_equivalent_responses(java: tuple[int, Any], python: tuple[int, Any]) -> None:
    assert differences(*java, *python) == []


@pytest.mark.parametrize(
    ("java", "python"),
    [
        ((500, None), (400, None)),
        ((200, body((1, 0.9))), (200, body((2, 0.9)))),
        ((200, body((1, 0.9))), (200, body())),
        ((200, body((1, 0.9))), (200, body((1, 0.8)))),
    ],
)
def test_different_responses(java: tuple[int, Any], python: tuple[int, Any]) -> None:
    assert len(differences(*java, *python)) == 1
