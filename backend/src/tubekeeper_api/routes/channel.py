import os
from types import NoneType
from typing import List

from litestar import Controller, delete, get, post
from litestar.connection import Request
from litestar.di import Provide
from litestar.exceptions import NotFoundException
from litestar.security.jwt import Token
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.exceptions import ConflictException
from tubekeeper_api.models import User
from tubekeeper_api.schemas import ChannelCreate, ChannelResponse
from tubekeeper_api.services.channel import ChannelService
from tubekeeper_api.settings import settings
from tubekeeper_api.youtube_extractor import YouTubeExtractor


async def get_channel_service(db: AsyncSession) -> ChannelService:
    max_comments = settings.max_comments_per_video
    extractor = YouTubeExtractor(max_comments=max_comments)
    return ChannelService(db, extractor)


class ChannelController(Controller):
    path = "/api/channels"
    dependencies = {
        "channel_service": Provide(get_channel_service),
    }

    @post()
    async def create_channel(
        self,
        request: Request[User, Token, NoneType],
        data: ChannelCreate,
        channel_service: ChannelService,
    ) -> ChannelResponse:
        try:
            channel = await channel_service.add_channel(
                data.url, user_id=request.user.id
            )
        except ValueError as e:
            raise ConflictException(detail=str(e)) from e

        categories = [
            assignment.category_id for assignment in channel.category_assignments
        ]

        return ChannelResponse(
            id=channel.id,
            youtube_id=channel.youtube_id,
            name=channel.name,
            description=channel.description,
            thumbnail_url=channel.thumbnail_url,
            subscriber_count=channel.subscriber_count,
            added_date=channel.added_date,
            last_updated=channel.last_updated,
            categories=categories,
        )

    @get()
    async def list_channels(
        self, request: Request[User, Token, NoneType], channel_service: ChannelService
    ) -> List[ChannelResponse]:
        channels = await channel_service.get_all_channels(user_id=request.user.id)

        return [
            ChannelResponse(
                id=channel.id,
                youtube_id=channel.youtube_id,
                name=channel.name,
                description=channel.description,
                thumbnail_url=channel.thumbnail_url,
                subscriber_count=channel.subscriber_count,
                added_date=channel.added_date,
                last_updated=channel.last_updated,
                categories=[
                    assignment.category_id
                    for assignment in channel.category_assignments
                ],
                video_count=channel.video_count,
            )
            for channel in channels
        ]

    @delete("/{channel_id:int}")
    async def delete_channel(
        self,
        request: Request[User, Token, NoneType],
        channel_id: int,
        channel_service: ChannelService,
    ) -> None:
        success = await channel_service.delete_channel(
            channel_id, user_id=request.user.id
        )
        if not success:
            raise NotFoundException(detail="Channel not found")

        return

    @post("/{channel_id:int}/refresh")
    async def refresh_channel(
        self,
        request: Request[User, Token, NoneType],
        channel_id: int,
        channel_service: ChannelService,
    ) -> dict:
        channel = await channel_service.get_channel(channel_id, user_id=request.user.id)
        if not channel:
            raise NotFoundException(detail="Channel not found")

        try:
            new_videos = await channel_service.refresh_channel_videos(channel)
        except Exception as e:
            return {"success": False, "error": str(e)}

        return {"success": True, "new_videos": new_videos}
