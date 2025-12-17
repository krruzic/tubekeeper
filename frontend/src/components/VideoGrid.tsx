import React from 'react';
import type { Video } from '../types';
import { API_BASE } from '../api';

interface VideoGridProps {
  videos: Video[];
  onVideoClick: (video: Video) => void;
  lastVisitTime?: string;
}

function formatDuration(seconds: number | null): string {
  if (!seconds) return 'N/A';
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = seconds % 60;

  if (hours > 0) {
    return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }
  return `${minutes}:${secs.toString().padStart(2, '0')}`;
}

function formatNumber(num: number | null): string {
  if (!num) return '0';
  if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
  if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
  return num.toString();
}

export default function VideoGrid({ videos, onVideoClick, lastVisitTime }: VideoGridProps) {
  if (!videos || videos.length === 0) {
    return (
      <div className="flex items-center justify-center h-64 text-gray-500 dark:text-gray-400">
        No videos found
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      {videos.map(video => (
        <div
          key={video.id}
          className="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden cursor-pointer hover:shadow-lg transition-shadow dark:hover:bg-gray-600"
          onClick={() => onVideoClick(video)}
        >
          <div className="relative overflow-hidden">
            <img
              src={`${API_BASE}/proxy/thumbnail?id=${encodeURIComponent(video.thumbnail_url)}` || '/placeholder.jpg'}
              alt={video.title}
              className={`w-full aspect-video object-cover ${video.watched ? 'blur-sm' : ''}`}
            />
            {video.watched && (
              <div className="absolute inset-0 bg-gray-300 bg-opacity-50 flex items-center justify-center">
                <i className="fas fa-eye text-gray-900 text-5xl opacity-70"></i>
              </div>
            )}
            {video.duration && (
              <div className="absolute bottom-2 right-2 bg-black bg-opacity-75 text-white text-xs px-1 rounded">
                {formatDuration(video.duration)}
              </div>
            )}
            {lastVisitTime && new Date(video.indexed_date) > new Date(lastVisitTime) && (
              <div className="absolute top-2 right-2 bg-blue-600 text-white text-xs px-2 py-1 rounded">
                New
              </div>
            )}
            {video.downloaded && (
              <div className="absolute top-2 right-2 bg-green-600 text-white text-xs px-2 py-1 rounded">
                Downloaded
              </div>
            )}
          </div>
          <div className="p-3">
            <h2 className="font-bold text-lg line-clamp-2 mb-1 dark:text-white">{video.channel_name}</h2>
            <h3 className="font-semibold text-sm line-clamp-2 mb-1 dark:text-white">
              {video.title}
            </h3>
            <div className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400">
              <span>{formatNumber(video.view_count)} views</span>
              <span>•</span>
              <span>{new Date(video.upload_date).toLocaleDateString()}</span>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
