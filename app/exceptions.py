from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domains.commands.exceptions import (
    CommandExecutionError,
    CommandExecutionTimeout,
    CommandNotFound,
    CommandVersionNotFound,
    InvalidCommandScript,
    ScriptValidationError,
)


def register_exception_handlers(app: FastAPI) -> None:
    """Registra os handlers que traduzem exceções de domínio em respostas HTTP."""

    @app.exception_handler(CommandNotFound)
    async def _not_found(request: Request, exc: CommandNotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": exc.message})

    @app.exception_handler(CommandVersionNotFound)
    async def _version_not_found(
        request: Request, exc: CommandVersionNotFound
    ) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": exc.message})

    @app.exception_handler(InvalidCommandScript)
    async def _invalid_script(
        request: Request, exc: InvalidCommandScript
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": exc.message})

    @app.exception_handler(ScriptValidationError)
    async def _script_validation(
        request: Request, exc: ScriptValidationError
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": exc.message})

    @app.exception_handler(CommandExecutionTimeout)
    async def _timeout(request: Request, exc: CommandExecutionTimeout) -> JSONResponse:
        return JSONResponse(status_code=504, content={"detail": exc.message})

    @app.exception_handler(CommandExecutionError)
    async def _exec_error(request: Request, exc: CommandExecutionError) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": exc.message})
