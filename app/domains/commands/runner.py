import asyncio
import logging
from typing import Any

from app.config import get_settings
from app.domains.commands.exceptions import (
    CommandExecutionError,
    CommandExecutionTimeout,
    InvalidCommandScript,
    ScriptValidationError,
)

logger = logging.getLogger(__name__)

HANDLER_NAME = "handler"


def _require(body: Any, *fields: str) -> Any:
    """Helper injetado nos scripts: valida campos obrigatórios do body (-> HTTP 422)."""
    missing = [f for f in fields if not isinstance(body, dict) or f not in body]
    if missing:
        raise ScriptValidationError(
            "campo(s) obrigatório(s) ausente(s) no body: " + ", ".join(missing)
        )
    return body


def _base_namespace() -> dict[str, Any]:
    """Nomes disponíveis como globais dentro do script (e do handler)."""
    return {"ValidationError": ScriptValidationError, "require": _require}


def _load_handler(script: str) -> Any:
    """Compila e carrega o script, devolvendo a função `handler`.

    ATENÇÃO: faz execução dinâmica de código vindo do banco (ver spec.md §10.1).
    Os scripts são tratados como conteúdo confiável nesta fase.
    TODO: isolar/sandbox (processo separado) + timeout duro antes de expor externamente.
    """
    try:
        compiled = compile(script, "<command>", "exec")
    except SyntaxError as exc:
        raise InvalidCommandScript(f"Erro de sintaxe no script: {exc}") from exc

    namespace = _base_namespace()
    try:
        exec(compiled, namespace)  # execução dinâmica intencional
    except Exception as exc:
        raise InvalidCommandScript(f"Falha ao carregar o script: {exc}") from exc

    handler = namespace.get(HANDLER_NAME)
    if not callable(handler):
        raise InvalidCommandScript(
            f"O script precisa definir uma função chamável `{HANDLER_NAME}(body)`."
        )
    return handler


def compile_and_check(script: str) -> None:
    """Valida o script no momento de gravar (create/update). Levanta InvalidCommandScript."""
    _load_handler(script)


async def execute_script(script: str, body: Any) -> Any:
    """Executa `handler(body)` em thread, com timeout. Devolve o retorno do script.

    - `ValidationError` / `require(...)` levantados pelo script -> HTTP 422.
    - Timeout -> HTTP 504.
    - Qualquer outra exceção -> HTTP 500 (bug/falha real).
    """
    handler = _load_handler(script)
    timeout = get_settings().command_timeout_seconds
    try:
        return await asyncio.wait_for(asyncio.to_thread(handler, body), timeout=timeout)
    except TimeoutError as exc:
        raise CommandExecutionTimeout(
            f"Execução excedeu o timeout de {timeout}s."
        ) from exc
    except ScriptValidationError, InvalidCommandScript:
        raise
    except Exception as exc:
        logger.exception("Falha ao executar o script do comando")
        raise CommandExecutionError(str(exc)) from exc
