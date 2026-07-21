import pytest

from app.domains.commands.exceptions import (
    CommandExecutionError,
    InvalidCommandScript,
)
from app.domains.commands.runner import compile_and_check, execute_script

ECHO_SCRIPT = "def handler(body):\n    return {'echo': body}"


def test_compile_and_check_ok() -> None:
    compile_and_check(ECHO_SCRIPT)


def test_compile_and_check_missing_handler() -> None:
    with pytest.raises(InvalidCommandScript):
        compile_and_check("x = 1")


def test_compile_and_check_syntax_error() -> None:
    with pytest.raises(InvalidCommandScript):
        compile_and_check("def handler(body) return body")


async def test_execute_script_returns_result() -> None:
    result = await execute_script(ECHO_SCRIPT, {"a": 1})

    assert result == {"echo": {"a": 1}}


async def test_execute_script_runtime_error() -> None:
    with pytest.raises(CommandExecutionError):
        await execute_script("def handler(body):\n    raise ValueError('boom')", {})
