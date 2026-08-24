from sqlalchemy import select

from database import get_db
from models import Subscriber


async def get_all_subscribers() -> list[Subscriber]:
    async with get_db() as session:
        stmt = select(Subscriber)
        result = await session.execute(stmt)
        subscribers = result.scalars().all()
        return list(subscribers)


async def delete_sub(name: int) -> bool | None:
    async with get_db() as session:
        stmt = select(Subscriber).where(Subscriber.chat_id == name)
        result = await session.execute(stmt)
        sub = result.scalar_one_or_none()
        if not sub:
            return None

        await session.delete(sub)
        await session.flush()
        return True


async def create_sub(name: int) -> Subscriber:
    async with get_db() as session:
        new_sub = Subscriber(chat_id=name)
        session.add(new_sub)
        await session.flush()
        await session.refresh(new_sub)
        return new_sub
