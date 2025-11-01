import React, { useState, useEffect, useRef, useCallback } from 'react';
import { api } from '../api';
import VideoGrid from './VideoGrid';
import type { Video, Stats } from '../types';
import { useTheme } from '../ThemeContext';

interface AllVideosViewProps {
  onVideoClick: (video: Video) => void;
  stats: Stats | null;
}

const VIDEOS_PER_PAGE = 50;

export default function AllVideosView({ onVideoClick, stats }: AllVideosViewProps) {
  const [videos, setVideos] = useState<Video[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [selectedPlaylist, setSelectedPlaylist] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);
  const { theme, toggleTheme } = useTheme();
  const observerTarget = useRef<HTMLDivElement>(null);

  const loadVideos = useCallback(async (reset: boolean = false) => {
    const currentOffset = reset ? 0 : offset;

    if (reset) {
      setLoading(true);
      setVideos([]);
      setOffset(0);
      setHasMore(true);
    } else {
      setLoadingMore(true);
    }

    try {
      const data = await api.videos.list({
        limit: VIDEOS_PER_PAGE,
        offset: currentOffset
      });

      const sorted = data.videos.sort((a, b) =>
        new Date(b.upload_date).getTime() - new Date(a.upload_date).getTime()
      );

      setVideos(prev => reset ? sorted : [...prev, ...sorted]);
      setOffset(currentOffset + VIDEOS_PER_PAGE);
      setHasMore(sorted.length === VIDEOS_PER_PAGE);
    } catch (err) {
      console.error('Failed to load videos:', err);
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }, [offset]);

  useEffect(() => {
    loadVideos(true);
  }, []);

  useEffect(() => {
    const observer = new IntersectionObserver(
      entries => {
        if (entries[0].isIntersecting && hasMore && !loadingMore && !loading) {
          loadVideos();
        }
      },
      { threshold: 0.1 }
    );

    if (observerTarget.current) {
      observer.observe(observerTarget.current);
    }

    return () => observer.disconnect();
  }, [hasMore, loadingMore, loading, loadVideos]);

  const playlists = Array.from(
    new Set(videos.map(v => v.playlist_source).filter(Boolean))
  ).sort() as string[];

  const filteredVideos = selectedPlaylist === null
    ? videos
    : videos.filter(v => v.playlist_source === selectedPlaylist);

  return (
    <div className="p-6">
      <div className="mb-6">
        <h2 className="text-2xl font-bold mb-4 dark:text-white">All Videos</h2>

        {playlists.length > 0 && (
          <div className="flex gap-2 border-b">
            <button
              onClick={() => setSelectedPlaylist(null)}
              className={`px-4 py-2 ${selectedPlaylist === null
                ? 'border-b-2 border-blue-600 text-blue-600'
                : 'text-gray-400 hover:text-blue-400'
                }`}
            >
              All ({videos.length})
            </button>
            {playlists.map(playlist => {
              const count = videos.filter(v => v.playlist_source === playlist).length;
              return (
                <button
                  key={playlist}
                  onClick={() => setSelectedPlaylist(playlist)}
                  className={`px-4 py-2 ${selectedPlaylist === playlist
                    ? 'border-b-2 border-blue-600 text-blue-600'
                    : 'text-gray-400 hover:text-blue-400'
                    }`}
                >
                  {playlist} ({count})
                </button>
              );
            })}
          </div>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-8">
          <div className="text-gray-500">Loading...</div>
        </div>
      ) : (
        <>
          <VideoGrid videos={filteredVideos} onVideoClick={onVideoClick} lastVisitTime={stats?.last_visit_time} />

          {hasMore && (
            <div ref={observerTarget} className="flex justify-center py-8">
              {loadingMore && <div className="text-gray-500">Loading more...</div>}
            </div>
          )}
        </>
      )}
    </div>
  );
}
