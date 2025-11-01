import React, { useState, useEffect, useRef } from 'react';
import { api } from '../api';
import type { Video, VideoDetail } from '../types';

declare global {
  interface Window {
    YT: any;
    onYouTubeIframeAPIReady: () => void;
  }
}

interface VideoModalProps {
  video: Video | null;
  onClose: () => void;
  onDownload: (videoId: number) => void;
}

export default function VideoModal({ video, onClose, onDownload }: VideoModalProps) {
  const [videoDetails, setVideoDetails] = useState<VideoDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const playerRef = useRef<any>(null);
  const hasMarkedWatchedRef = useRef(false);
  const checkIntervalRef = useRef<number | null>(null);

  useEffect(() => {
    if (video) {
      setLoading(true);
      hasMarkedWatchedRef.current = false;
      api.videos.get(video.id)
        .then(setVideoDetails)
        .catch(err => console.error('Failed to load video details:', err))
        .finally(() => setLoading(false));
    }

    return () => {
      if (checkIntervalRef.current) {
        clearInterval(checkIntervalRef.current);
      }
      if (playerRef.current) {
        playerRef.current.destroy();
      }
    };
  }, [video]);

  useEffect(() => {
    if (!video || video.downloaded || loading) return;

    const initializePlayer = () => {
      if (!window.YT || !window.YT.Player) {
        setTimeout(initializePlayer, 100);
        return;
      }

      if (playerRef.current) {
        playerRef.current.destroy();
      }

      playerRef.current = new window.YT.Player(`youtube-player-${video.id}`, {
        videoId: video.youtube_id,
        events: {
          onReady: () => {
            checkIntervalRef.current = window.setInterval(() => {
              if (playerRef.current && playerRef.current.getCurrentTime && playerRef.current.getDuration) {
                const currentTime = playerRef.current.getCurrentTime();
                const duration = playerRef.current.getDuration();

                if (duration > 0) {
                  const percentage = (currentTime / duration) * 100;

                  if (percentage >= 50 && !hasMarkedWatchedRef.current) {
                    hasMarkedWatchedRef.current = true;
                    api.videos.markWatched(video.id)
                      .catch(err => console.error('Failed to mark video as watched:', err));

                    if (checkIntervalRef.current) {
                      clearInterval(checkIntervalRef.current);
                    }
                  }
                }
              }
            }, 1000);
          }
        }
      });
    };

    initializePlayer();

    return () => {
      if (checkIntervalRef.current) {
        clearInterval(checkIntervalRef.current);
      }
    };
  }, [video, loading]);

  if (!video) return null;

  const handleBackdropClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center z-50 p-4"
      onClick={handleBackdropClick}
    >
      <div className="bg-white dark:bg-gray-800 rounded-lg max-w-5xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-white dark:bg-gray-800 border-b dark:border-gray-700 p-4 flex justify-between items-center">
          <h2 className="text-xl font-semibold truncate flex-1 mr-4 dark:text-white">
            {video.title}
          </h2>
          <button
            onClick={onClose}
            className="text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200 text-2xl"
          >
            ×
          </button>
        </div>

        <div className="p-4">
          {loading ? (
            <div className="flex justify-center py-8">
              <div className="text-gray-500 dark:text-gray-400">Loading...</div>
            </div>
          ) : (
            <>
              <div className="aspect-video bg-black mb-4">
                {video.downloaded ? (
                  <video
                    controls
                    className="w-full h-full"
                    src={api.videos.getFileUrl(video.id)}
                  />
                ) : (
                  <div id={`youtube-player-${video.id}`} className="w-full h-full"></div>
                )}
              </div>

              <div className="mb-4 flex items-center justify-between">
                <div className="text-sm text-gray-600 dark:text-gray-400">
                  <span>{video.view_count?.toLocaleString() || 0} views</span>
                  <span className="mx-2">•</span>
                  <span>{new Date(video.upload_date).toLocaleDateString()}</span>
                  {video.like_count && (
                    <>
                      <span className="mx-2">•</span>
                      <span>{video.like_count.toLocaleString()} likes</span>
                    </>
                  )}
                </div>
                {!video.downloaded && (
                  <button
                    onClick={() => onDownload(video.id)}
                    className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
                  >
                    Download
                  </button>
                )}
              </div>

              {videoDetails?.description && (
                <div className="mb-6">
                  <h3 className="font-semibold mb-2 dark:text-white">Description</h3>
                  <p className="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">
                    {videoDetails.description}
                  </p>
                </div>
              )}

              {videoDetails?.comments && videoDetails.comments.length > 0 && (
                <div>
                  <h3 className="font-semibold mb-3 dark:text-white">
                    Comments ({videoDetails.comments.length})
                  </h3>
                  <div className="space-y-4">
                    {videoDetails.comments.map(comment => (
                      <div key={comment.id} className="border-b dark:border-gray-700 pb-3">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="font-semibold text-sm dark:text-white">
                            {comment.author}
                          </span>
                          <span className="text-xs text-gray-500 dark:text-gray-400">
                            {new Date(comment.posted_date).toLocaleDateString()}
                          </span>
                        </div>
                        <p className="text-sm text-gray-700 dark:text-gray-300">
                          {comment.text}
                        </p>
                        {comment.like_count > 0 && (
                          <div className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                            {comment.like_count} likes
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
