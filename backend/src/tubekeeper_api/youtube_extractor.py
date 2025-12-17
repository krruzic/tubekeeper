import json
import logging
import re
import time
from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import yt_dlp

logger = logging.getLogger(__name__)


class YouTubeExtractor:
    def __init__(self, max_comments: int = 100):
        self.max_comments = max_comments

    def _get_ydl_opts(self, extract_comments: bool = False) -> Dict[str, Any]:
        opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
            "skip_download": True,
        }
        if extract_comments:
            opts["getcomments"] = True
            opts["extractor_args"] = {
                "youtube": {
                    "max_comments": [str(self.max_comments)],
                },
            }
        return opts

    @staticmethod
    def extract_channel_id(url: str) -> Optional[str]:
        patterns = [
            r"youtube\.com/channel/([a-zA-Z0-9_-]+)",
            r"youtube\.com/@([a-zA-Z0-9_-]+)",
            r"youtube\.com/c/([a-zA-Z0-9_-]+)",
            r"youtube\.com/user/([a-zA-Z0-9_-]+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return url if url else None

    def get_channel_info(self, channel_url: str) -> Dict[str, Any]:
        opts = self._get_ydl_opts()
        opts["extract_flat"] = "in_playlist"
        opts["playlistend"] = 0

        logger.info("Fetching channel info for %s", channel_url)
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(channel_url, download=False)
            logger.info("Finished fetching channel info for %s", channel_url)
            return {
                "youtube_id": info.get("channel_id") or info.get("id"),
                "name": info.get("channel")
                or info.get("uploader")
                or info.get("title"),
                "description": info.get("description"),
                "thumbnail_url": self._get_best_thumbnail(info.get("thumbnails", [])),
                "subscriber_count": info.get("subscriber_count")
                or info.get("channel_follower_count"),
            }

    def get_channel_videos(
        self, channel_url: str, max_videos: int = 10, since: Optional[datetime] = None
    ) -> Generator[Dict[str, Any], None, None]:
        def _process_entries(
            entries: List[Dict[str, Any]], playlist_source="Videos"
        ) -> Generator[Dict[str, Any], None, None]:
            for entry in entries:
                if not entry:
                    continue
                if not entry.get("view_count"):
                    continue
                if not entry.get("id"):
                    continue

                video_data = self.get_video_info(entry["id"])
                time.sleep(0.2)

                if since and video_data.get("upload_date"):
                    upload_datetime: datetime = video_data["upload_date"]
                    if upload_datetime.date() < (since.date() - timedelta(days=1)):
                        break

                video_data["playlist_source"] = playlist_source

                yield video_data

        opts = self._get_ydl_opts()
        opts["extract_flat"] = True
        opts["playlistend"] = max_videos

        logger.info("Getting channel videos for %s since %s", channel_url, since)
        with yt_dlp.YoutubeDL(opts) as ydl:
            channel_data = ydl.extract_info(
                channel_url,
                download=False,
            )
            logger.info("Basic video data for channel %s fetched", channel_url)

            base_entries = channel_data.get("entries", [])
            for item in base_entries:
                if not item.get("view_count"):  # nested playlist
                    real_entries = item.get("entries", [])
                    yield from _process_entries(
                        real_entries, item.get("title").split(" - ")[-1]
                    )
                else:
                    yield from _process_entries([item])

            logger.info("Finished getting channel videos for %s", channel_url)

    def get_video_info(self, video_id: str) -> Dict[str, Any]:
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        with yt_dlp.YoutubeDL(self._get_ydl_opts()) as ydl:
            info = ydl.extract_info(video_url, download=False)

            return {
                "youtube_id": info.get("id"),
                "title": info.get("title"),
                "description": info.get("description"),
                "upload_date": self._parse_upload_date(info.get("upload_date")),
                "duration": info.get("duration"),
                "view_count": info.get("view_count"),
                "like_count": info.get("like_count"),
                "thumbnail_url": self._get_best_thumbnail(info.get("thumbnails", [])),
            }

    def get_video_comments(self, video_id: str) -> List[Dict[str, Any]]:
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        with yt_dlp.YoutubeDL(self._get_ydl_opts(extract_comments=True)) as ydl:
            info = ydl.extract_info(video_url, download=False)

            comments = []
            comment_data = info.get("comments", [])

            for comment in comment_data[: self.max_comments]:
                comments.append(
                    {
                        "author": comment.get("author"),
                        "text": comment.get("text"),
                        "like_count": comment.get("like_count", 0),
                        "posted_date": self._parse_timestamp(comment.get("timestamp")),
                    }
                )

            return comments

    @staticmethod
    def _get_best_thumbnail(thumbnails: List[Dict[str, Any]]) -> Optional[str]:
        if not thumbnails:
            return None
        sorted_thumbs = sorted(
            thumbnails, key=lambda x: x.get("preference", 0), reverse=True
        )
        return sorted_thumbs[0].get("url")

    @staticmethod
    def _parse_upload_date(date_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return datetime.fromtimestamp(0, timezone.utc)
        try:
            return datetime.strptime(str(date_str), "%Y%m%d")
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _parse_timestamp(timestamp: Optional[int]) -> Optional[datetime]:
        if timestamp is None:
            return None
        try:
            return datetime.fromtimestamp(timestamp)
        except (ValueError, TypeError, OSError):
            return None

    def download_video(
        self, video_id: str, output_path: str, quality: str = "bestvideo+bestaudio/best"
    ) -> str:
        video_url = f"https://www.youtube.com/watch?v={video_id}"

        ydl_opts = {
            "format": quality,
            "outtmpl": f"{output_path}/%(id)s.%(ext)s",
            "quiet": True,
            "no_warnings": True,
            "merge_output_format": "mp4",
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=True)
            filename = ydl.prepare_filename(info)
            return filename
