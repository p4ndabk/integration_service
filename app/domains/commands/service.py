import uuid
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.commands.exceptions import (
    CommandNotFound,
    CommandVersionNotFound,
)
from app.domains.commands.models import Command, CommandVersion
from app.domains.commands.runner import compile_and_check, execute_script
from app.domains.commands.schemas import CommandCreate, CommandUpdate


async def _snapshot(db: AsyncSession, command: Command) -> None:
    """Grava uma versão (snapshot) do estado atual do comando no histórico."""
    result = await db.execute(
        select(func.count())
        .select_from(CommandVersion)
        .where(CommandVersion.command_id == command.id)
    )
    next_version = result.scalar_one() + 1
    db.add(
        CommandVersion(
            command_id=command.id,
            version=next_version,
            name=command.name,
            script=command.script,
            body=command.body,
            method=command.method,
        )
    )
    await db.commit()


async def create_command(db: AsyncSession, data: CommandCreate) -> Command:
    compile_and_check(data.script)
    command = Command(**data.model_dump())
    db.add(command)
    await db.commit()
    await db.refresh(command)
    await _snapshot(db, command)
    return command


async def list_commands(db: AsyncSession) -> list[Command]:
    result = await db.execute(select(Command).order_by(Command.created_at))
    return list(result.scalars().all())


async def get_command(db: AsyncSession, command_id: uuid.UUID) -> Command:
    command = await db.get(Command, command_id)
    if command is None:
        raise CommandNotFound(f"Comando {command_id} não encontrado.")
    return command


async def update_command(
    db: AsyncSession, command_id: uuid.UUID, data: CommandUpdate
) -> Command:
    command = await get_command(db, command_id)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("script") is not None:
        compile_and_check(changes["script"])
    for field, value in changes.items():
        setattr(command, field, value)
    await db.commit()
    await db.refresh(command)
    await _snapshot(db, command)
    return command


async def delete_command(db: AsyncSession, command_id: uuid.UUID) -> None:
    command = await get_command(db, command_id)
    await db.execute(
        delete(CommandVersion).where(CommandVersion.command_id == command_id)
    )
    await db.delete(command)
    await db.commit()


async def list_versions(
    db: AsyncSession, command_id: uuid.UUID
) -> list[CommandVersion]:
    await get_command(db, command_id)
    result = await db.execute(
        select(CommandVersion)
        .where(CommandVersion.command_id == command_id)
        .order_by(CommandVersion.version.desc())
    )
    return list(result.scalars().all())


async def restore_version(
    db: AsyncSession, command_id: uuid.UUID, version_id: uuid.UUID
) -> Command:
    await get_command(db, command_id)
    version = await db.get(CommandVersion, version_id)
    if version is None or version.command_id != command_id:
        raise CommandVersionNotFound(
            f"Versão {version_id} não encontrada para o comando {command_id}."
        )
    data = CommandUpdate(
        name=version.name,
        script=version.script,
        body=version.body,
        method=version.method,
    )
    return await update_command(db, command_id, data)


async def run_command(db: AsyncSession, command_id: uuid.UUID, body: Any) -> Any:
    command = await get_command(db, command_id)
    return await execute_script(command.script, body)
