import os
from datetime import datetime
from types import NoneType

from litestar import Controller, get, post
from litestar.connection import Request
from litestar.di import Provide
from litestar.security.jwt import Token
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.database import get_db
from tubekeeper_api.models import Channel, User, UserSetting, Video
from tubekeeper_api.schemas import StatsResponse
from tubekeeper_api.services.channel import ChannelService
from tubekeeper_api.youtube_extractor import YouTubeExtractor


async def get_channel_service(db: AsyncSession) -> ChannelService:
    max_comments = int(os.getenv("MAX_COMMENTS_PER_VIDEO", "100"))
    extractor = YouTubeExtractor(max_comments=max_comments)
    return ChannelService(db, extractor)


class SystemController(Controller):
    path = "/api"
    dependencies = {"channel_service": Provide(get_channel_service)}

    @get("/stats")
    async def get_stats(
        self, request: Request[User, Token, NoneType], db: AsyncSession
    ) -> StatsResponse:
        channel_count = await db.scalar(select(func.count(Channel.id)))
        video_count = await db.scalar(select(func.count(Video.id)))
        downloaded_count = await db.scalar(
            select(func.count(Video.id)).where(Video.downloaded == True)
        )
        last_visit_time_result = await db.execute(
            select(UserSetting.last_visit_time).where(
                UserSetting.user_id == request.user.id
            )
        )
        last_visit_time = last_visit_time_result.scalar_one_or_none()
        if not last_visit_time:
            last_visit_time = datetime.utcnow()

        media_path = os.getenv("MEDIA_PATH", "./data/media")
        storage_used = 0
        if os.path.exists(media_path):
            for root, dirs, files in os.walk(media_path):
                storage_used += sum(
                    os.path.getsize(os.path.join(root, file)) for file in files
                )

        return StatsResponse(
            channel_count=channel_count or 0,
            video_count=video_count or 0,
            downloaded_video_count=downloaded_count or 0,
            storage_used_bytes=storage_used,
            last_visit_time=last_visit_time,
        )

    @post("/refresh-all")
    async def refresh_all(self, channel_service: ChannelService) -> dict:
        results = await channel_service.refresh_all_channels()
        return results
