import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from tubekeeper_api.database import AsyncSessionLocal
from tubekeeper_api.models import Channel, ChannelCategory, Comment, Video
from tubekeeper_api.services.youtube_background_worker import (
    RefreshChannelTask,
    YouTubeBackgroundWorker,
    youtube_worker,
)
from tubekeeper_api.settings import settings
from tubekeeper_api.youtube_extractor import YouTubeExtractor

logger = logging.getLogger(__name__)


class ChannelService:
    def __init__(self, db: AsyncSession, extractor: YouTubeExtractor):
        self.db = db
        self.extractor = extractor
        self.worker = youtube_worker

    async def add_channel(self, channel_url: str, user_id: int) -> Channel:
        try:
            channel_info = self.extractor.get_channel_info(channel_url)
        except Exception as e:
            logger.error(f"Failed to extract channel info from {channel_url}: {e}")
            raise ValueError(f"Failed to extract channel information: {str(e)}")

        result = await self.db.execute(
            select(Channel).where(
                Channel.youtube_id == channel_info["youtube_id"],
                Channel.user_id == user_id,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise ValueError("Channel already exists")

        channel: Channel = Channel(**channel_info, user_id=user_id)
        self.db.add(channel)
        await self.db.flush()
        await self.db.refresh(channel)

        self.worker.enqueue(
            RefreshChannelTask(
                youtube_channel_id=channel_info["youtube_id"],
                channel_id=channel.id,
                user_id=user_id,
            )
        )
        return channel

    async def get_all_channels(self, user_id: Optional[int] = None) -> List[Channel]:
        if user_id is None:
            video_count_subq = (
                select(func.count(Video.id))
                .where(Video.channel_id == Channel.id)
                .correlate(Channel)
                .scalar_subquery()
                .label("video_count")
            )
        else:
            video_count_subq = (
                select(func.count(Video.id))
                .where(Video.channel_id == Channel.id, Channel.user_id == user_id)
                .correlate(Channel)
                .scalar_subquery()
                .label("video_count")
            )

        result = await self.db.execute(
            select(Channel, video_count_subq).options(
                selectinload(Channel.category_assignments)
            )
        )

        channels_with_counts = []
        for channel, count in result.all():
            channel.video_count = count
            channels_with_counts.append(channel)

        return channels_with_counts

    async def get_channel(self, channel_id: int, user_id: int) -> Optional[Channel]:
        result = await self.db.execute(
            select(Channel).where(Channel.id == channel_id, Channel.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def delete_channel(self, channel_id: int, user_id: int) -> bool:
        channel = await self.get_channel(channel_id, user_id)
        if not channel:
            return False

        await self.db.delete(channel)
        return True

    async def refresh_channel_videos(
        self, channel: Channel, since: Optional[datetime] = None
    ) -> None:
        self.worker.enqueue(
            RefreshChannelTask(
                youtube_channel_id=channel.youtube_id,
                channel_id=channel.id,
                since=since,
            )
        )

    async def refresh_all_channels(self) -> None:
        channels = await self.get_all_channels()

        for channel in channels:
            self.worker.enqueue(
                RefreshChannelTask(
                    youtube_channel_id=channel.youtube_id, channel_id=channel.id
                )
            )
