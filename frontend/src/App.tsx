import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, useNavigate } from 'react-router-dom';
import { ThemeProvider, useTheme } from './ThemeContext';
import Sidebar from './components/Sidebar';
import ChannelGrid from './components/ChannelGrid';
import ChannelView from './components/ChannelView';
import AllVideosView from './components/AllVideosView';
import VideoModal from './components/VideoModal';
import LoginModal from './components/LoginModal';
import { api, setAuthToken } from './api';
import type { Channel, Category, Video, Stats } from './types';

function AppContent() {
  const [channels, setChannels] = useState<Channel[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [selectedVideo, setSelectedVideo] = useState<Video | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isCheckingAuth, setIsCheckingAuth] = useState<boolean>(true);
  const { theme, toggleTheme } = useTheme();

  const navigate = useNavigate();

  useEffect(() => {
    const token = document.cookie
      .split('; ')
      .find(row => row.startsWith('auth_token='))
      ?.split('=')[1];

    if (token) {
      setIsAuthenticated(true);
    }
    setIsCheckingAuth(false);
  }, []);

  const loadChannels = async () => {
    try {
      const data = await api.channels.list();
      setChannels(data);
    } catch (err) {
      console.error('Failed to load channels:', err);
    }
  };

  const loadCategories = async () => {
    try {
      const data = await api.categories.list();
      setCategories(data);
    } catch (err) {
      console.error('Failed to load categories:', err);
    }
  };

  const loadStats = async () => {
    try {
      const data = await api.system.stats();
      setStats(data);
    } catch (err) {
      console.error('Failed to load stats:', err);
    }
  };

  useEffect(() => {
    if (isAuthenticated) {
      loadChannels();
      loadCategories();
      loadStats();
    }
  }, [isAuthenticated]);

  const handleRefresh = () => {
    loadChannels();
    loadCategories();
    loadStats();
  };

  const handleVideoClick = (video: Video) => {
    setSelectedVideo(video);
  };

  const handleCloseModal = () => {
    setSelectedVideo(null);
  };

  const handleDownload = async (videoId: number) => {
    try {
      await api.videos.download(videoId);
      alert('Video queued for download');
    } catch (err) {
      alert('Failed to queue download: ' + (err instanceof Error ? err.message : 'Unknown error'));
    }
  };

  const handleLogin = (token: string) => {
    document.cookie = `auth_token=${token}; path=/; max-age=604800`;
    setAuthToken(token);
    setIsAuthenticated(true);
  };


  if (isCheckingAuth) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-50 dark:bg-gray-900">
        <div className="text-gray-500">Loading...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LoginModal onLogin={handleLogin} />;
  }

  return (
    <div className="flex h-screen bg-gray-50 dark:bg-gray-900">
      <Sidebar onNavigate={(path) => navigate(path)} stats={stats} />

      <div className="flex-1 flex flex-col">
        <main className="flex-1 overflow-y-auto bg-gray-50 dark:bg-gray-900">
          <Routes>
            <Route
              path="/"
              element={
                <ChannelGrid
                  channels={channels}
                  categories={categories}
                  onRefresh={handleRefresh}
                />
              }
            />
            <Route
              path="/channel/:channelId"
              element={
                <ChannelView
                  channels={channels}
                  onVideoClick={handleVideoClick}
                  stats={stats}
                />
              }
            />
            <Route
              path="/all-videos"
              element={
                <AllVideosView
                  onVideoClick={handleVideoClick}
                  stats={stats}
                />
              }
            />
          </Routes>
        </main>
      </div>

      {selectedVideo && (
        <VideoModal
          video={selectedVideo}
          onClose={handleCloseModal}
          onDownload={handleDownload}
        />
      )}
    </div>
  );
}

function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AppContent />
      </BrowserRouter>
    </ThemeProvider>
  );
}

export default App;
