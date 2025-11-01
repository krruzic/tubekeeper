import React from 'react';
import { useTheme } from '../ThemeContext';
import type { Stats } from '../types';

interface SidebarProps {
  onNavigate: (path: string) => void;
  stats: Stats | null;
}

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
}

export default function Sidebar({ onNavigate, stats }: SidebarProps) {
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="w-48 bg-gray-100 dark:bg-gray-800 h-screen border-r dark:border-gray-700 flex flex-col">
      <div className="p-4">
        <h2 className="text-xl font-bold mb-4 dark:text-white">TubeKeeper</h2>

        <div className="space-y-2 mb-4">
          <button
            onClick={() => onNavigate('/')}
            className="w-full text-left px-3 py-2 rounded hover:bg-gray-200 dark:hover:bg-gray-700 dark:text-white"
          >
            Channels
          </button>
          <button
            onClick={() => onNavigate('/all-videos')}
            className="w-full text-left px-3 py-2 rounded hover:bg-gray-200 dark:hover:bg-gray-700 dark:text-white"
          >
            All Videos
          </button>
        </div>
      </div>

      <div className="mt-auto p-2 border-t dark:border-gray-700 space-y-3">
        {stats && (
          <div className="text-sm text-gray-600 dark:text-gray-400 space-y-2">
            <div className="flex justify-between">
              <span>Channels</span>
              <span className="font-semibold dark:text-gray-300">{stats.channel_count}</span>
            </div>
            <div className="flex justify-between">
              <span>Videos</span>
              <span className="font-semibold dark:text-gray-300">{stats.video_count}</span>
            </div>
            <div className="flex justify-between">
              <span>Downloaded</span>
              <span className="font-semibold dark:text-gray-300">{stats.downloaded_video_count}</span>
            </div>
            <div className="flex justify-between">
              <span>Storage</span>
              <span className="font-semibold dark:text-gray-300">{formatBytes(stats.storage_used_bytes)}</span>
            </div>
            <div className="flex flex-col">
              <span>Last visit</span>
              <span className="font-semibold dark:text-gray-300 text-right">{new Date(stats.last_visit_time).toLocaleString()}</span>
            </div>
          </div>
        )}
        <button
          onClick={toggleTheme}
          className="float-end text-right p-2 rounded hover:bg-gray-200 dark:hover:bg-gray-700 dark:text-white text-sm"
        >
          {theme === 'light' ? <i className="fas fa-moon" /> : <i className="fas fa-sun" />}
        </button>
      </div>
    </div>
  );
}
