import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def check_database(db: AsyncSession) -> bool:
    """Verifica a conectividade com o banco executando um SELECT trivial."""
    try:
        await db.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("Health check do banco de dados falhou")
        return False
