from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from tubekeeper_api.models import Category, Channel, ChannelCategory


class CategoryService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_category(self, name: str, user_id: int) -> Category:
        result = await self.db.execute(
            select(Category).where(Category.name == name, Category.user_id == user_id)
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise ValueError("Category with this name already exists")

        category = Category(name=name)
        self.db.add(category)
        await self.db.flush()
        return category

    async def get_all_categories(self, user_id: int) -> List[tuple[Category, int]]:
        result = await self.db.execute(
            select(
                Category, func.count(ChannelCategory.channel_id).label("channel_count")
            )
            .where(Category.user_id == user_id)
            .outerjoin(ChannelCategory)
            .group_by(Category.id)
            .order_by(Category.name)
        )
        return list(result.all())

    async def get_category(self, category_id: int, user_id: int) -> Optional[Category]:
        result = await self.db.execute(
            select(Category).where(
                Category.id == category_id, Category.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def update_category(
        self, category_id: int, name: str, user_id: int
    ) -> Optional[Category]:
        category = await self.get_category(category_id, user_id)
        if not category:
            return None

        result = await self.db.execute(
            select(Category).where(
                Category.name == name,
                Category.id != category_id,
                Category.user_id == user_id,
            )
        )
        if result.scalar_one_or_none():
            raise ValueError("Category with this name already exists")

        category.name = name
        return category

    async def delete_category(self, category_id: int, user_id: int) -> bool:
        category = await self.get_category(category_id, user_id)
        if not category:
            return False

        await self.db.delete(category)
        return True

    async def assign_channels(
        self, category_id: int, channel_ids: List[int], user_id: int
    ) -> int:
        category = await self.get_category(category_id, user_id)
        if not category:
            raise ValueError("Category not found")

        result = await self.db.execute(
            select(Channel.id).where(
                Channel.id.in_(channel_ids), Channel.user_id == user_id
            )
        )
        valid_channel_ids = [row[0] for row in result.all()]

        result = await self.db.execute(
            select(ChannelCategory).where(
                ChannelCategory.category_id == category_id,
                ChannelCategory.channel_id.in_(valid_channel_ids),
                ChannelCategory.user_id == user_id,
            )
        )
        existing_ids = {row.channel_id for row in result.all()}

        added = 0
        for channel_id in valid_channel_ids:
            if channel_id not in existing_ids:
                assignment = ChannelCategory(
                    channel_id=channel_id, category_id=category_id, user_id=user_id
                )
                self.db.add(assignment)
                added += 1

        return added

    async def remove_channel(
        self, category_id: int, channel_id: int, user_id: int
    ) -> bool:
        result = await self.db.execute(
            select(ChannelCategory).where(
                ChannelCategory.category_id == category_id,
                ChannelCategory.channel_id == channel_id,
                ChannelCategory.user_id == user_id,
            )
        )
        assignment = result.scalar_one_or_none()

        if not assignment:
            return False

        await self.db.delete(assignment)
        return True

    async def get_channels_in_category(
        self, category_id: int, user_id: int
    ) -> List[Channel]:
        result = await self.db.execute(
            select(Channel)
            .join(ChannelCategory)
            .where(
                ChannelCategory.category_id == category_id, Channel.user_id == user_id
            )
            .order_by(Channel.name)
        )
        return list(result.scalars().all())
