export interface Channel {
  id: number;
  youtube_id: string;
  name: string;
  description: string | null;
  thumbnail_url: string | null;
  subscriber_count: number | null;
  added_date: string;
  last_updated: string | null;
  categories: number[];
  video_count: number;
}

export interface Video {
  id: number;
  channel_id: number;
  channel_name: string;
  youtube_id: string;
  title: string;
  description: string | null;
  upload_date: string;
  duration: number | null;
  view_count: number | null;
  like_count: number | null;
  thumbnail_url: string | null;
  downloaded: boolean;
  indexed_date: string;
  playlist_source: string | null;
  watched: boolean;
}

export interface VideoDetail extends Video {
  comments: Comment[];
}

export interface Comment {
  id: number;
  author: string;
  text: string;
  like_count: number;
  posted_date: string;
}

export interface Category {
  id: number;
  name: string;
  created_date: string;
  channel_count: number;
}

export interface DownloadQueue {
  id: number;
  video_id: number;
  status: string;
  queued_date: string;
  completed_date: string | null;
  error_message: string | null;
}

export interface Stats {
  channel_count: number;
  video_count: number;
  downloaded_video_count: number;
  storage_used_bytes: number;
  last_visit_time: string;
}

export interface VideoListResponse {
  videos: Video[];
  total: number;
  limit: number;
  offset: number;
}

export interface VideoFilters {
  channel_id?: number;
  category_id?: number;
  downloaded?: boolean;
  limit?: number;
  offset?: number;
}

export interface AuthToken {
  token: string;
}
