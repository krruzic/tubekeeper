import React, { useState } from 'react';
import { api } from '../api';
import type { Channel, Category } from '../types';

interface CategoryModalProps {
  channel: Channel;
  categories: Category[];
  onClose: () => void;
  onRefresh: () => void;
}

export default function CategoryModal({ channel, categories, onClose, onRefresh }: CategoryModalProps) {
  const [selectedCategories, setSelectedCategories] = useState<Set<number>>(
    new Set(channel.categories)
  );
  const [isAddingCategory, setIsAddingCategory] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState('');
  const [error, setError] = useState('');

  const handleToggleCategory = async (categoryId: number) => {
    const isCurrentlySelected = selectedCategories.has(categoryId);

    try {
      if (isCurrentlySelected) {
        await api.categories.removeChannel(categoryId, channel.id);
        const newSelected = new Set(selectedCategories);
        newSelected.delete(categoryId);
        setSelectedCategories(newSelected);
      } else {
        await api.categories.assignChannels(categoryId, [channel.id]);
        const newSelected = new Set(selectedCategories);
        newSelected.add(categoryId);
        setSelectedCategories(newSelected);
      }
      onRefresh();
    } catch (err) {
      console.error('Failed to toggle category:', err);
    }
  };

  const handleAddCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    try {
      const newCategory = await api.categories.create(newCategoryName);
      await api.categories.assignChannels(newCategory.id, [channel.id]);
      const newSelected = new Set(selectedCategories);
      newSelected.add(newCategory.id);
      setSelectedCategories(newSelected);
      setNewCategoryName('');
      setIsAddingCategory(false);
      onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
    }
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
          <h2 className="text-xl font-semibold dark:text-white">
            Manage Categories for {channel.name}
          </h2>
          <button
            onClick={onClose}
            className="text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-200 text-2xl"
          >
            X
          </button>
        </div>

        <div className="p-4 space-y-2">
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

          {isAddingCategory ? (
            <form onSubmit={handleAddCategory} className="mt-4 space-y-2">
              <input
                type="text"
                value={newCategoryName}
                onChange={(e) => setNewCategoryName(e.target.value)}
                placeholder="New category name"
                className="w-full px-3 py-2 border dark:border-gray-600 rounded dark:bg-gray-700 dark:text-white"
                autoFocus
              />
              {error && <div className="text-sm text-red-600">{error}</div>}
              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
                >
                  Create
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setIsAddingCategory(false);
                    setNewCategoryName('');
                    setError('');
                  }}
                  className="flex-1 bg-gray-300 dark:bg-gray-600 text-gray-700 dark:text-gray-200 px-4 py-2 rounded hover:bg-gray-400 dark:hover:bg-gray-500"
                >
                  Cancel
                </button>
              </div>
            </form>
          ) : (
            <button
              onClick={() => setIsAddingCategory(true)}
              className="w-full mt-2 bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-200 px-4 py-2 rounded hover:bg-gray-200 dark:hover:bg-gray-600"
            >
              + Add New Category
            </button>
          )}
        </div>

        <div className="border-t dark:border-gray-700 p-4">
          <button
            onClick={onClose}
            className="w-full bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
