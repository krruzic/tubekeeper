import asyncio
import logging
from datetime import datetime
from typing import List, Optional

import bcrypt
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from tubekeeper_api.database import AsyncSessionLocal
from tubekeeper_api.models import User, UserSetting
from tubekeeper_api.services.youtube_background_worker import (
    RefreshChannelTask,
    YouTubeBackgroundWorker,
    youtube_worker,
)
from tubekeeper_api.settings import settings
from tubekeeper_api.youtube_extractor import YouTubeExtractor

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user(self, user_id: int) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_users(self) -> List[User]:
        result = await self.db.execute(select(User))
        return list(result.scalars().all())

    async def update_last_visit_time(self, user_id: int) -> None:
        result = await self.db.execute(
            select(UserSetting).where(UserSetting.user_id == user_id)
        )
        user_setting = result.scalar_one_or_none()
        if not user_setting:
            raise ValueError("UserSetting not found")

        user_setting.last_visit_time = datetime.utcnow()
        await self.db.flush()

    async def create_user(self, username: str, password: str) -> User:
        # check if user already exists
        result = await self.db.execute(select(User).where(User.username == username))
        if result.scalar_one_or_none():
            raise ValueError("User already exists")
        # hash password with bcrypt
        hashed_password = bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")
        user = User(username=username, password=hashed_password)
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        if not user:
            return None
        if not bcrypt.checkpw(password.encode("utf-8"), user.password.encode("utf-8")):
            return None
        return user
