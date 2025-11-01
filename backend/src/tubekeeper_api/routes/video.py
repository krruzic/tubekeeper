import os
from types import NoneType
from typing import List

from litestar import Controller, get, post
from litestar.connection import Request
from litestar.di import Provide
from litestar.exceptions import NotFoundException
from litestar.response import File
from litestar.security.jwt import Token
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.models import User
from tubekeeper_api.schemas import (
    CommentResponse,
    DownloadQueueResponse,
    VideoDetailResponse,
    VideoResponse,
)
from tubekeeper_api.services.user import UserService
from tubekeeper_api.services.video import VideoService
from tubekeeper_api.settings import settings
from tubekeeper_api.youtube_extractor import YouTubeExtractor


async def get_user_service(db: AsyncSession) -> UserService:
    return UserService(db)


async def get_video_service(db: AsyncSession) -> VideoService:
    max_comments = settings.max_comments_per_video
    extractor = YouTubeExtractor(max_comments=max_comments)
    return VideoService(db, extractor)


class VideoController(Controller):
    path = "/api/videos"
    dependencies = {
        "video_service": Provide(get_video_service),
        "user_service": Provide(get_user_service),
    }

    @get()
    async def list_videos(
        self,
        request: Request[User, Token, NoneType],
        video_service: VideoService,
        user_service: UserService,
        channel_id: int | None = None,
        category_id: int | None = None,
        downloaded: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        videos, total = await video_service.get_videos(
            user_id=request.user.id,
            channel_id=channel_id,
            category_id=category_id,
            downloaded=downloaded,
            limit=limit,
            offset=offset,
        )

        await user_service.update_last_visit_time(request.user.id)

        return {
            "videos": [
                VideoResponse(
                    id=video.id,
                    channel_id=video.channel_id,
                    channel_name=video.channel.name,
                    youtube_id=video.youtube_id,
                    title=video.title,
                    description=video.description,
                    upload_date=video.upload_date,
                    duration=video.duration,
                    view_count=video.view_count,
                    like_count=video.like_count,
                    thumbnail_url=video.thumbnail_url,
                    downloaded=video.downloaded,
                    indexed_date=video.indexed_date,
                    playlist_source=video.playlist_source,
                    watched=video.watched or False,
                )
                for video in videos
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    @get("/{video_id:int}")
    async def get_video(
        self,
        request: Request[User, Token, NoneType],
        video_id: int,
        video_service: VideoService,
    ) -> VideoDetailResponse:
        video = await video_service.get_video(video_id, user_id=request.user.id)
        if not video:
            raise NotFoundException(detail="Video not found")

        return VideoDetailResponse(
            id=video.id,
            channel_id=video.channel_id,
            youtube_id=video.youtube_id,
            title=video.title,
            description=video.description,
            upload_date=video.upload_date,
            duration=video.duration,
            view_count=video.view_count,
            like_count=video.like_count,
            thumbnail_url=video.thumbnail_url,
            downloaded=video.downloaded,
            indexed_date=video.indexed_date,
            channel_name=video.channel.name,
            comments=[
                CommentResponse(
                    id=comment.id,
                    author=comment.author,
                    text=comment.text,
                    like_count=comment.like_count,
                    posted_date=comment.posted_date,
                )
                for comment in video.comments
            ],
            watched=video.watched,
            playlist_source=video.playlist_source,
        )

    @post("/{video_id:int}/download")
    async def queue_download(
        self,
        request: Request[User, Token, NoneType],
        video_id: int,
        video_service: VideoService,
    ) -> DownloadQueueResponse:
        try:
            download = await video_service.queue_download(
                video_id, user_id=request.user.id
            )
        except ValueError as e:
            raise NotFoundException(detail=str(e))

        return DownloadQueueResponse(
            id=download.id,
            video_id=download.video_id,
            status=download.status,
            queued_date=download.queued_date,
            completed_date=download.completed_date,
            error_message=download.error_message,
        )

    @get("/{video_id:int}/file")
    async def serve_video(
        self,
        request: Request[User, Token, NoneType],
        video_id: int,
        video_service: VideoService,
    ) -> File:
        video = await video_service.get_video(video_id, user_id=request.user.id)
        if not video or not video.downloaded or not video.download_path:
            raise NotFoundException(detail="Video file not found")

        if not os.path.exists(video.download_path):
            raise NotFoundException(detail="Video file not found on disk")

        return File(path=video.download_path, filename=f"{video.youtube_id}.mp4")

    @post("/{video_id:int}/watched")
    async def set_watched(
        self,
        request: Request[User, Token, NoneType],
        video_id: int,
        video_service: VideoService,
    ) -> None:
        await video_service.set_watched(video_id, user_id=request.user.id)


class DownloadController(Controller):
    path = "/api/downloads"
    dependencies = {"video_service": Provide(get_video_service)}

    @get()
    async def list_downloads(
        self, request: Request[User, Token, NoneType], video_service: VideoService
    ) -> List[DownloadQueueResponse]:
        downloads = await video_service.get_download_queue(user_id=request.user.id)

        return [
            DownloadQueueResponse(
                id=download.id,
                video_id=download.video_id,
                status=download.status,
                queued_date=download.queued_date,
                completed_date=download.completed_date,
                error_message=download.error_message,
            )
            for download in downloads
        ]
