import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams } from 'react-router-dom';
import { api, API_BASE } from '../api';
import VideoGrid from './VideoGrid';
import type { Channel, Video, Stats } from '../types';

interface ChannelViewProps {
  channels: Channel[];
  onVideoClick: (video: Video) => void;
  stats: Stats | null;
}

const VIDEOS_PER_PAGE = 50;

export default function ChannelView({ channels, onVideoClick, stats }: ChannelViewProps) {
  const { channelId } = useParams<{ channelId: string }>();
  const [videos, setVideos] = useState<Video[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(true);
  const [selectedPlaylist, setSelectedPlaylist] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);
  const observerTarget = useRef<HTMLDivElement>(null);

  const channel = channels.find(c => c.id === Number(channelId));

  const loadVideos = useCallback(async (reset: boolean = false) => {
    if (!channelId) return;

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
        channel_id: Number(channelId),
        limit: VIDEOS_PER_PAGE,
        offset: currentOffset
      });

      setVideos(prev => reset ? data.videos : [...prev, ...data.videos]);
      setOffset(currentOffset + VIDEOS_PER_PAGE);
      setHasMore(data.videos.length === VIDEOS_PER_PAGE);
    } catch (err) {
      console.error('Failed to load videos:', err);
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }, [channelId, offset]);

  useEffect(() => {
    loadVideos(true);
  }, [channelId]);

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

  if (!channel) {
    return (
      <div className="p-6">
        <div className="text-gray-500">Channel not found</div>
      </div>
    );
  }

  return (
    <div className="p-6">
      <div className="mb-6">
        <div className="flex items-center gap-4 mb-4">
          {channel.thumbnail_url && (
            <img
              src={`${API_BASE}/proxy/channel?icon=${encodeURIComponent(channel.thumbnail_url)}` || '/placeholder.jpg'}
              alt={channel.name}
              className="w-16 h-16 rounded-full"
            />
          )}
          <div>
            <h2 className="text-2xl font-bold dark:text-white">{channel.name}</h2>
            <div className="text-sm text-gray-600 dark:text-gray-400">
              {channel.subscriber_count?.toLocaleString() || 0} subscribers
            </div>
          </div>
        </div>

        {playlists.length > 0 && (
          <div className="flex gap-2 border-b dark:border-gray-700">
            <button
              onClick={() => setSelectedPlaylist(null)}
              className={`px-4 py-2 ${selectedPlaylist === null
                ? 'border-b-2 border-blue-600 text-blue-600 dark:text-blue-400'
                : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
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
                    ? 'border-b-2 border-blue-600 text-blue-600 dark:text-blue-400'
                    : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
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
          <div className="text-gray-500 dark:text-gray-400">Loading...</div>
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
