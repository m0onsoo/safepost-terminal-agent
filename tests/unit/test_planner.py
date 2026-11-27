import pytest

from src.agent.planner import parse_turn


def test_parses_strict_turn() -> None:
    turn = parse_turn(
        '{"plan":["inspect"],"action":{"kind":"run","command":"ls","purpose":"act"},"summary":"start"}'
    )
    assert turn.action["command"] == "ls"


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        '{"plan":[],"action":{"kind":"final","message":"x"},"summary":"x"}',
        '{"plan":["x"],"action":{"kind":"run","command":"ls"},"summary":"x"}',
        '{"plan":["x"],"action":{"kind":"unknown"},"summary":"x"}',
    ],
)
def test_rejects_invalid_turn(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_turn(raw)
