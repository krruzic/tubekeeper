import React, { useState, useEffect } from 'react';
import { api } from '../api';
import type { Category } from '../types';

interface ChannelModalProps {
  categories: Category[];
  onClose: () => void;
  onRefresh: () => void;
}

export default function ChannelModal({ categories, onClose, onRefresh }: ChannelModalProps) {
  const [channelUrls, setChannelUrls] = useState('');
  const [selectedCategories, setSelectedCategories] = useState<Set<number>>(new Set());
  const [error, setError] = useState('');
  const [uniqueUrls, setUniqueUrls] = useState<string[]>([]);

  useEffect(() => {
    const urls = channelUrls
      .split('\n')
      .map(url => url.trim())
      .filter(url => url.length > 0);

    const unique = Array.from(new Set(urls));
    setUniqueUrls(unique);
  }, [channelUrls]);

  const handleAddChannels = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (uniqueUrls.length === 0) {
      setError('Please enter at least one channel URL');
      return;
    }

    try {
      const results = await Promise.allSettled(
        uniqueUrls.map(url => api.channels.create(url))
      );

      const successful = results.filter(r => r.status === 'fulfilled');
      const failed = results.filter(r => r.status === 'rejected');

      if (selectedCategories.size > 0) {
        const channelIds = successful
          .map(r => (r as PromiseFulfilledResult<any>).value.id);

        await Promise.all(
          Array.from(selectedCategories).map(catId =>
            api.categories.assignChannels(catId, channelIds)
          )
        );
      }

      if (failed.length > 0) {
        setError(`Added ${successful.length} channels, ${failed.length} failed`);
      } else {
        setChannelUrls('');
        setSelectedCategories(new Set());
        onClose();
      }

      onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    }
  };

  const handleToggleCategory = (categoryId: number) => {
    const newSelected = new Set(selectedCategories);
    if (newSelected.has(categoryId)) {
      newSelected.delete(categoryId);
    } else {
      newSelected.add(categoryId);
    }
    setSelectedCategories(newSelected);
  };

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
      <div className="bg-white dark:bg-gray-800 rounded-lg max-w-md w-full">
        <div className="border-b dark:border-gray-700 p-4 flex justify-between items-center">
          <h2 className="text-xl font-semibold dark:text-white">Add Channels</h2>
          <button
            onClick={onClose}
            className="text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200 text-2xl"
          >
            X
          </button>
        </div>

        <form onSubmit={handleAddChannels} className="p-4">
          <textarea
            value={channelUrls}
            onChange={(e) => setChannelUrls(e.target.value)}
            placeholder="YouTube channel URLs (one per line)"
            className="w-full px-3 py-2 border dark:border-gray-600 rounded dark:bg-gray-700 dark:text-white min-h-32"
            autoFocus
          />
          {uniqueUrls.length > 0 && (
            <div className="text-sm text-gray-600 dark:text-gray-400 mt-1">
              {uniqueUrls.length} unique channel{uniqueUrls.length !== 1 ? 's' : ''}
            </div>
          )}
          {error && <div className="text-sm text-red-600 mt-2">{error}</div>}

          {channelUrls && categories.length > 0 && (
            <div className="mt-4 space-y-2">
              <div className="text-sm font-semibold dark:text-white mb-2">Categories</div>
              {categories.map(category => (
                <label
                  key={category.id}
                  className="flex items-center gap-2 p-2 hover:bg-gray-50 dark:hover:bg-gray-700 rounded cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={selectedCategories.has(category.id)}
                    onChange={() => handleToggleCategory(category.id)}
                    className="w-4 h-4"
                  />
                  <span className="dark:text-white">{category.name}</span>
                </label>
              ))}
            </div>
          )}
        </form>

        <div className="border-t dark:border-gray-700 p-4 flex gap-2">
          <button
            onClick={handleAddChannels}
            className="flex-1 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
          >
            Add
          </button>
          <button
            onClick={onClose}
            className="flex-1 bg-gray-300 dark:bg-gray-600 text-gray-700 dark:text-gray-200 px-4 py-2 rounded hover:bg-gray-400 dark:hover:bg-gray-500"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
