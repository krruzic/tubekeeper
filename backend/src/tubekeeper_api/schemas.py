from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class UserLogin(BaseModel):
    username: str
    password: str


class ChannelCreate(BaseModel):
    url: str


class ChannelResponse(BaseModel):
    id: int
    youtube_id: str
    name: str
    description: Optional[str]
    thumbnail_url: Optional[str]
    subscriber_count: Optional[int]
    added_date: datetime
    last_updated: Optional[datetime]
    categories: List[int] = []
    video_count: int = 0


class VideoResponse(BaseModel):
    id: int
    channel_id: int
    channel_name: str
    youtube_id: str
    title: str
    description: Optional[str]
    upload_date: datetime
    duration: Optional[int]
    view_count: Optional[int]
    like_count: Optional[int]
    thumbnail_url: Optional[str]
    downloaded: bool
    indexed_date: datetime
    playlist_source: Optional[str]
    watched: bool


class VideoDetailResponse(VideoResponse):
    comments: List["CommentResponse"] = []


class CommentResponse(BaseModel):
    id: int
    author: str
    text: str
    like_count: int
    posted_date: datetime


class CategoryCreate(BaseModel):
    name: str


class CategoryUpdate(BaseModel):
    name: str


class CategoryResponse(BaseModel):
    id: int
    name: str
    created_date: datetime
    channel_count: int = 0


class ChannelCategoryAssignment(BaseModel):
    channel_ids: List[int]


class DownloadQueueResponse(BaseModel):
    id: int
    video_id: int
    status: str
    queued_date: datetime
    completed_date: Optional[datetime]
    error_message: Optional[str]


class StatsResponse(BaseModel):
    channel_count: int
    video_count: int
    downloaded_video_count: int
    storage_used_bytes: int
    last_visit_time: datetime


class VideoFilters(BaseModel):
    channel_id: Optional[int] = None
    category_id: Optional[int] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    downloaded: Optional[bool] = None
    limit: int = Field(default=50, le=200)
    offset: int = Field(default=0, ge=0)
