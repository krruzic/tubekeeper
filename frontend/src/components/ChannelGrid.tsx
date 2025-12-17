import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, API_BASE } from '../api';
import type { Channel, Category } from '../types';
import CategoryModal from './CategoryModal';
import ChannelModal from './ChannelModal';

interface ChannelGridProps {
  channels: Channel[];
  categories: Category[];
  onRefresh: () => void;
}

export default function ChannelGrid({ channels, categories, onRefresh }: ChannelGridProps) {
  const navigate = useNavigate();
  const [selectedCategory, setSelectedCategory] = useState<number | null>(null);
  const [isAddingChannel, setIsAddingChannel] = useState(false);
  const [managingChannel, setManagingChannel] = useState<Channel | null>(null);

  const filteredChannels = selectedCategory === null
    ? channels
    : channels.filter(c => c.categories.includes(selectedCategory));

  const handleDeleteCategory = async () => {
    if (selectedCategory === null) return;

    const category = categories.find(c => c.id === selectedCategory);
    if (!category) return;

    if (confirm(`Delete category "${category.name}"?`)) {
      try {
        await api.categories.delete(selectedCategory);
        setSelectedCategory(null);
        onRefresh();
      } catch (err) {
        alert('Failed to delete category: ' + (err instanceof Error ? err.message : 'Unknown error'));
      }
    }
  };

  return (
    <div className="p-6">
      <div className="mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-2xl font-bold dark:text-white">Channels</h2>
          <button
            onClick={() => setIsAddingChannel(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
          >
            Add Channel
          </button>
        </div>

        <div className="flex gap-2 border-b dark:border-gray-700">
          <button
            onClick={() => setSelectedCategory(null)}
            className={`px-4 py-2 ${selectedCategory === null
              ? 'border-b-2 border-blue-600 text-blue-600 dark:text-blue-400'
              : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
              }`}
          >
            All ({channels.length})
          </button>
          {categories.map(category => (
            <button
              key={category.id}
              onClick={() => setSelectedCategory(category.id)}
              className={`px-4 py-2 ${selectedCategory === category.id
                ? 'border-b-2 border-blue-600 text-blue-600 dark:text-blue-400'
                : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
                }`}
            >
              {category.name} ({category.channel_count})
            </button>
          ))}
        </div>
      </div>

      {filteredChannels.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16">
          <div className="text-gray-300 dark:text-gray-700 text-9xl mb-4">
            <i className="fas fa-inbox"></i>
          </div>
          <div className="text-gray-500 dark:text-gray-400 text-xl mb-6">No channels</div>
          {selectedCategory !== null && (
            <button
              onClick={handleDeleteCategory}
              className="bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700"
            >
              Delete Category
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {filteredChannels.map(channel => (
            <div key={channel.id} className="bg-white dark:bg-gray-800 rounded-lg shadow overflow-hidden relative group">
              <button
                onClick={async (e) => {
                  e.stopPropagation();
                  if (confirm(`Delete channel "${channel.name}"?`)) {
                    try {
                      await api.channels.delete(channel.id);
                      onRefresh();
                    } catch (err) {
                      alert('Failed to delete channel: ' + (err instanceof Error ? err.message : 'Unknown error'));
                    }
                  }
                }}
                className="absolute top-2 right-2 bg-red-600 text-white w-8 h-8 rounded-full opacity-0 group-hover:opacity-100 transition-opacity z-10 flex items-center justify-center hover:bg-red-700"
              >
                <i className="fas fa-times"></i>
              </button>
              <div
                className="cursor-pointer"
                onClick={() => navigate(`/channel/${channel.id}`)}
              >
                <img
                  src={`${API_BASE}/proxy/channel?icon=${encodeURIComponent(channel.thumbnail_url)}` || '/placeholder.jpg'}
                  alt={channel.name}
                  className="w-full aspect-video object-cover"
                />
                <div className="p-3">
                  <h3 className="font-semibold text-sm mb-1 dark:text-white">
                    {channel.name}
                  </h3>
                  <div className="flex flex-wrap gap-1 items-center">
                    <div className="text-xs text-gray-600 dark:text-gray-400 mb-2">
                      {channel.subscriber_count?.toLocaleString() || 0} subscribers
                    </div>
                    <span className="text-xs text-gray-600 dark:text-gray-400 mb-2">|</span>
                    <div className="text-xs text-gray-600 dark:text-gray-400 mb-2">
                      {channel.video_count || 0} videos
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-1 items-center">
                    {channel.categories.map(catId => {
                      const category = categories.find(c => c.id === catId);
                      return category ? (
                        <span
                          key={catId}
                          className="inline-block bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 text-xs px-2 py-1 rounded-full"
                        >
                          {category.name}
                        </span>
                      ) : null;
                    })}
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setManagingChannel(channel);
                      }}
                      className="inline-flex items-center justify-center bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-300 w-6 h-6 rounded-full hover:bg-blue-100 dark:hover:bg-blue-900/50"
                    >
                      <i className="fas fa-plus text-xs"></i>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {isAddingChannel && (
        <ChannelModal
          categories={categories}
          onClose={() => setIsAddingChannel(false)}
          onRefresh={onRefresh}
        />
      )}

      {managingChannel && (
        <CategoryModal
          channel={managingChannel}
          categories={categories}
          onClose={() => setManagingChannel(null)}
          onRefresh={onRefresh}
        />
      )}
    </div>
  );
}
