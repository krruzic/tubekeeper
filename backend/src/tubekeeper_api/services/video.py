import logging
from datetime import datetime
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from tubekeeper_api.models import Channel, ChannelCategory, Comment, Download, Video
from tubekeeper_api.youtube_extractor import YouTubeExtractor

logger = logging.getLogger(__name__)


class VideoService:
    def __init__(self, db: AsyncSession, extractor: YouTubeExtractor):
        self.db = db
        self.extractor = extractor

    async def get_videos(
        self,
        user_id: int,
        channel_id: Optional[int] = None,
        category_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        downloaded: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[List[Video], int]:
        query = select(Video)
        count_query = select(func.count(Video.id)).where(Video.user_id == user_id)

        if channel_id:
            query = query.where(Video.channel_id == channel_id)
            count_query = count_query.where(Video.channel_id == channel_id)

        if category_id:
            query = (
                query.join(Channel)
                .join(ChannelCategory)
                .where(ChannelCategory.category_id == category_id)
            )
            count_query = (
                count_query.join(Channel)
                .join(ChannelCategory)
                .where(ChannelCategory.category_id == category_id)
            )

        if date_from:
            query = query.where(Video.upload_date >= date_from)
            count_query = count_query.where(Video.upload_date >= date_from)

        if date_to:
            query = query.where(Video.upload_date <= date_to)
            count_query = count_query.where(Video.upload_date <= date_to)

        if downloaded is not None:
            query = query.where(Video.downloaded == downloaded)
            count_query = count_query.where(Video.downloaded == downloaded)

        query = query.order_by(Video.upload_date.desc()).limit(limit).offset(offset)

        result = await self.db.execute(query)
        videos = list(result.scalars().all())

        count_result = await self.db.execute(count_query)
        total = count_result.scalar_one()

        return videos, total

    async def get_video(
        self, video_id: int, user_id: Optional[int] = None
    ) -> Optional[Video]:
        if not user_id:
            result = await self.db.execute(
                select(Video)
                .where(Video.id == video_id)
                .options(selectinload(Video.comments))
            )
        else:
            result = await self.db.execute(
                select(Video)
                .where(Video.id == video_id, Video.user_id == user_id)
                .options(selectinload(Video.comments))
            )
        return result.scalar_one_or_none()

    async def refresh_video_comments(self, video: Video) -> int:
        try:
            comments_data = self.extractor.get_video_comments(video.youtube_id)
        except Exception as e:
            logger.error(f"Failed to get comments for video {video.id}: {e}")
            raise

        await self.db.execute(select(Comment).where(Comment.video_id == video.id))

        for comment_data in comments_data:
            comment = Comment(video_id=video.id, **comment_data)
            self.db.add(comment)

        return len(comments_data)

    async def queue_download(self, video_id: int, user_id: int) -> Download:
        video = await self.get_video(video_id, user_id)
        if not video:
            raise ValueError("Video not found")

        result = await self.db.execute(
            select(Download).where(Download.video_id == video_id)
        )
        existing = result.scalar_one_or_none()

        if existing:
            if existing.status in ["pending", "downloading"]:
                raise ValueError("Download already queued or in progress")
            existing.status = "pending"
            existing.queued_date = datetime.utcnow()
            existing.completed_date = None
            existing.error_message = None
            return existing

        download = Download(video_id=video_id, status="pending")
        self.db.add(download)
        await self.db.flush()

        return download

    async def get_download_queue(self, user_id: int) -> List[Download]:
        result = await self.db.execute(
            select(Download)
            .where(
                Download.status.in_(["pending", "downloading", "failed"]),
                Download.user_id == user_id,
            )
            .order_by(Download.queued_date)
        )
        return list(result.scalars().all())

    async def update_download_status(
        self,
        download_id: int,
        status: str,
        file_path: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> Optional[Download]:
        result = await self.db.execute(
            select(Download).where(Download.id == download_id)
        )
        download = result.scalar_one_or_none()

        if not download:
            return None

        download.status = status

        if status == "completed":
            download.completed_date = datetime.utcnow()
            if file_path:
                video = await self.get_video(download.video_id)
                if video:
                    video.downloaded = True
                    video.download_path = file_path

        if error_message:
            download.error_message = error_message

        return download

    async def set_watched(self, video_id: int, user_id: int) -> None:
        video = await self.get_video(video_id, user_id)
        if not video:
            raise ValueError("Video not found")

        video.watched = True
        await self.db.flush()
