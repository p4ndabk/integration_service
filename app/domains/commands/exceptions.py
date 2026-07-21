class CommandError(Exception):
    """Base das exceções do domínio de comandos."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class CommandNotFound(CommandError):
    """Comando não existe no banco."""


class CommandVersionNotFound(CommandError):
    """Versão de histórico não existe (ou não pertence ao comando)."""


class InvalidCommandScript(CommandError):
    """Script inválido: erro de sintaxe ou sem `handler(body)` chamável."""


class ScriptValidationError(CommandError):
    """Erro de validação levantado pelo próprio script (via `ValidationError`/`require`)."""


class CommandExecutionError(CommandError):
    """Falha durante a execução do script."""


class CommandExecutionTimeout(CommandError):
    """Execução do script excedeu o timeout configurado."""
