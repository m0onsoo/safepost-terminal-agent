from training.scripts.prepare_data import convert_assistant, repo_group


def test_repo_group_keeps_owner_and_repository() -> None:
    messages = [{"role": "user", "content": "work in /workspace/python__mypy__0.820"}]
    assert repo_group(messages) == "python__mypy"


def test_converter_normalizes_workspace_and_rejects_shell() -> None:
    safe = "<function=execute_bash><parameter=command>python /workspace/python__mypy__0.820/check.py</parameter></function>"
    converted = convert_assistant(safe, 1)
    assert converted is not None
    assert '"command": "python ./check.py"' in converted
    unsafe = "<function=execute_bash><parameter=command>cat a | sh</parameter></function>"
    assert convert_assistant(unsafe, 2) is None
