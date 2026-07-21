import uuid
from typing import Any

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.domains.commands import service
from app.domains.commands.schemas import (
    CommandCreate,
    CommandOut,
    CommandUpdate,
    CommandVersionOut,
    RunResult,
)

router = APIRouter(tags=["commands"])


@router.post(
    "/commands", response_model=CommandOut, status_code=status.HTTP_201_CREATED
)
async def create_command(
    data: CommandCreate, db: AsyncSession = Depends(get_db)
) -> CommandOut:
    command = await service.create_command(db, data)
    return CommandOut.model_validate(command)


@router.get("/commands", response_model=list[CommandOut])
async def list_commands(db: AsyncSession = Depends(get_db)) -> list[CommandOut]:
    commands = await service.list_commands(db)
    return [CommandOut.model_validate(c) for c in commands]


@router.get("/commands/{command_id}", response_model=CommandOut)
async def get_command(
    command_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> CommandOut:
    command = await service.get_command(db, command_id)
    return CommandOut.model_validate(command)


@router.patch("/commands/{command_id}", response_model=CommandOut)
async def update_command(
    command_id: uuid.UUID,
    data: CommandUpdate,
    db: AsyncSession = Depends(get_db),
) -> CommandOut:
    command = await service.update_command(db, command_id, data)
    return CommandOut.model_validate(command)


@router.delete("/commands/{command_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_command(
    command_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> None:
    await service.delete_command(db, command_id)


@router.get("/commands/{command_id}/versions", response_model=list[CommandVersionOut])
async def list_versions(
    command_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> list[CommandVersionOut]:
    versions = await service.list_versions(db, command_id)
    return [CommandVersionOut.model_validate(v) for v in versions]


@router.post(
    "/commands/{command_id}/versions/{version_id}/restore",
    response_model=CommandOut,
)
async def restore_version(
    command_id: uuid.UUID,
    version_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> CommandOut:
    command = await service.restore_version(db, command_id, version_id)
    return CommandOut.model_validate(command)


@router.post("/run/commands/{command_id}", response_model=RunResult)
async def run_command(
    command_id: uuid.UUID,
    body: dict[str, Any],
    db: AsyncSession = Depends(get_db),
) -> RunResult:
    result = await service.run_command(db, command_id, body)
    return RunResult(result=result)
