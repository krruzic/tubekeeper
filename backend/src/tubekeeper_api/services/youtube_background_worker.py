import asyncio
import logging
import os
import queue
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum, auto
from typing import Optional, Union

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.database import AsyncSessionLocal
from tubekeeper_api.models import Channel, Download, Video
from tubekeeper_api.settings import settings
from tubekeeper_api.youtube_extractor import YouTubeExtractor

logger = logging.getLogger(__name__)


class TaskType(Enum):
    GET_VIDEO_INFO = auto()
    GET_CHANNEL_VIDEOS = auto()
    REFRESH_CHANNEL = auto()


@dataclass
class GetVideoInfoTask:
    video_id: str
    callback: Optional[callable] = None
    type: TaskType = TaskType.GET_VIDEO_INFO


@dataclass
class GetChannelVideosTask:
    channel_url: str
    max_videos: int
    callback: Optional[callable] = None
    type: TaskType = TaskType.GET_CHANNEL_VIDEOS


@dataclass
class RefreshChannelTask:
    youtube_channel_id: str
    channel_id: int
    user_id: int
    since: Optional[datetime] = None
    callback: Optional[callable] = None
    type: TaskType = TaskType.REFRESH_CHANNEL


Task = Union[GetVideoInfoTask, GetChannelVideosTask, RefreshChannelTask]


class YouTubeBackgroundWorker:
    def __init__(
        self,
        refresh_interval_seconds: int = 360,
        media_path: str = "./data/media",
        max_comments: int = 100,
        download_quality: str = "bestvideo+bestaudio/best",
    ):
        self.queue: queue.Queue[Task] = queue.Queue()
        self.refresh_interval = timedelta(seconds=refresh_interval_seconds)
        self.media_path = media_path
        self.max_comments = max_comments
        self.download_quality = download_quality
        self.extractor = YouTubeExtractor(max_comments=max_comments)
        self.running = False
        self.thread: Optional[threading.Thread] = None

        os.makedirs(media_path, exist_ok=True)
        logger.info("YouTubeBackgroundWorker initialized")

    async def start(self):
        """Start the background worker thread"""
        if self.running:
            logger.warning("Worker already running")
            return

        self.running = True
        self.thread = threading.Thread(
            target=lambda: asyncio.run(self._worker_loop()), daemon=True
        )
        self.thread.start()

        await asyncio.gather(
            self.refresh_loop(),
            self.download_loop(),
        )
        logger.info("YouTubeBackgroundWorker started")

    def stop(self):
        """Stop the background worker thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("YouTubeBackgroundWorker stopped")

    def enqueue(self, task: Task):
        """Add a task to the queue"""
        self.queue.put(task)
        logger.debug(f"Task enqueued: {task.type.name}")

    async def _worker_loop(self):
        """Main worker loop that processes tasks"""
        logger.info("Worker loop started")

        while self.running:
            try:
                task = self.queue.get(timeout=1, block=True)
                await self._process_task(task)
                self.queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                if self.running:
                    logger.error("Error in worker loop: %s", e)

        logger.info("Worker loop stopped")

    async def _process_task(self, task: Task):
        """Process a single task based on its type"""
        try:
            if task.type == TaskType.GET_VIDEO_INFO:
                self._get_video_info(task)
            elif task.type == TaskType.GET_CHANNEL_VIDEOS:
                self._get_channel_videos(task)
            elif task.type == TaskType.REFRESH_CHANNEL:
                await self._refresh_channel(task)
            else:
                logger.error(f"Unknown task type: %s", task.type)
                return

            logger.debug(f"Task completed: %s", task.type.name)

        except Exception as e:
            logger.error(f"Failed to process task {task.type.name}: {e}")
            if task.callback:
                task.callback(None)

    def _get_video_info(self, task: GetVideoInfoTask) -> None:
        """Fetch video information"""
        logger.info("Fetching video info for: %s", task.video_id)
        video_data = self.extractor.get_video_info(task.video_id)

    def _get_channel_videos(self, task: GetChannelVideosTask) -> None:
        """Fetch channel videos"""
        logger.info("Fetching channel videos from: %s", task.channel_url)
        videos = self.extractor.get_channel_videos(task.channel_url, task.max_videos)

    async def _refresh_channel(self, task: RefreshChannelTask) -> None:
        """Refresh channel"""
        logger.info("Refreshing channel: %s", task.youtube_channel_id)

        channel_url = f"https://www.youtube.com/channel/{task.youtube_channel_id}"
        try:
            async for video_data in self._process_channel_videos(
                channel_url,
                settings.max_videos_per_channel,
                task.since,
                task.channel_id,
            ):
                async with AsyncSessionLocal() as db:
                    try:
                        result = await db.execute(
                            select(Video).where(
                                Video.youtube_id == video_data["youtube_id"]
                            )
                        )
                        existing = result.scalar_one_or_none()

                        if existing:
                            logger.info(f"Updating video %s", video_data["youtube_id"])
                            for key, value in video_data.items():
                                if key != "youtube_id":
                                    setattr(existing, key, value)
                        else:
                            logger.info(f"Adding video %s", video_data["youtube_id"])
                            video = Video(
                                channel_id=task.channel_id,
                                user_id=task.user_id,
                                **video_data,
                            )
                            db.add(video)

                        await db.commit()
                    finally:
                        await db.close()
        except Exception as e:
            logger.error(
                "Failed to refresh videos for channel %s: %s", task.channel_id, e
            )
            raise

    async def refresh_loop(self):
        logger.info("Starting refresh loop")

        while self.running:
            try:
                async with AsyncSessionLocal() as db:
                    try:
                        result = await db.execute(
                            select(Channel).where(
                                (Channel.last_updated == None)
                                | (
                                    Channel.last_updated
                                    < datetime.utcnow() - self.refresh_interval
                                )
                            )
                        )
                        channels = list(result.scalars().all())
                    finally:
                        await db.close()

                if channels:
                    logger.info(f"Refreshing {len(channels)} channels")
                    for channel in channels:
                        try:
                            channel_url = (
                                f"https://www.youtube.com/channel/{channel.youtube_id}"
                            )

                            new_videos = 0
                            async for video_data in self._process_channel_videos(
                                channel_url,
                                settings.max_videos_per_channel,
                                channel.last_updated,
                                channel.id,
                            ):
                                async with AsyncSessionLocal() as channel_db:
                                    try:
                                        result = await channel_db.execute(
                                            select(Video).where(
                                                Video.youtube_id
                                                == video_data["youtube_id"]
                                            )
                                        )
                                        existing = result.scalar_one_or_none()

                                        if existing:
                                            for key, value in video_data.items():
                                                if key != "youtube_id":
                                                    setattr(existing, key, value)
                                        else:
                                            video = Video(
                                                channel_id=channel.id,
                                                **video_data,
                                                user_id=channel.user_id,
                                            )
                                            channel_db.add(video)
                                            new_videos += 1

                                        await channel_db.commit()
                                    finally:
                                        await channel_db.close()

                            async with AsyncSessionLocal() as channel_db:
                                try:
                                    result = await channel_db.execute(
                                        select(Channel).where(Channel.id == channel.id)
                                    )
                                    channel_obj = result.scalar_one()
                                    channel_obj.last_updated = datetime.utcnow()
                                    await channel_db.commit()
                                finally:
                                    await channel_db.close()

                            logger.info(
                                f"Refreshed channel {channel.name}: {new_videos} new videos"
                            )
                        except Exception as e:
                            logger.error(
                                f"Failed to refresh channel {channel.name}: {e}"
                            )

            except Exception as e:
                logger.error(f"Error in refresh loop: {e}")

            await asyncio.sleep(300)

    async def _process_channel_videos(
        self,
        channel_url: str,
        max_videos: int,
        since: Optional[datetime],
        channel_id: int,
    ):
        loop = asyncio.get_event_loop()

        def get_all_videos():
            return list(
                self.extractor.get_channel_videos(channel_url, max_videos, since)
            )

        videos = await loop.run_in_executor(None, get_all_videos)

        for video_data in videos:
            yield video_data

    async def download_loop(self) -> None:
        logger.info("Starting download loop")

        while self.running:
            try:
                async with AsyncSessionLocal() as db:
                    try:
                        result = await db.execute(
                            select(Download)
                            .where(Download.status == "pending")
                            .order_by(Download.queued_date)
                            .limit(1)
                        )
                        download = result.scalar_one_or_none()

                        if download:
                            await self.process_download(db, download)
                            await db.commit()
                        else:
                            await asyncio.sleep(10)
                    finally:
                        await db.close()

            except Exception as e:
                logger.error(f"Error in download loop: {e}")
                await asyncio.sleep(10)

    async def process_download(self, db: AsyncSession, download: Download) -> None:
        logger.info(f"Processing download {download.id} for video {download.video_id}")

        download.status = "downloading"
        await db.commit()

        try:
            result = await db.execute(
                select(Video).where(Video.id == download.video_id)
            )
            video = result.scalar_one_or_none()

            if not video:
                raise ValueError(f"Video {download.id} not found")

            file_path = await asyncio.to_thread(
                self.extractor.download_video,
                video.youtube_id,
                self.media_path,
                self.download_quality,
            )

            download.status = "completed"
            download.completed_date = datetime.utcnow()
            video.downloaded = True
            video.download_path = file_path

            logger.info(f"Download {download.id} completed: {file_path}")

        except Exception as e:
            logger.error(f"Download {download.id} failed: {e}")
            download.status = "failed"
            download.error_message = str(e)


youtube_worker = YouTubeBackgroundWorker(
    refresh_interval_seconds=settings.refresh_interval,
    media_path=settings.media_path,
    max_comments=settings.max_comments_per_video,
    download_quality=settings.download_quality,
)
