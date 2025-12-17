import type {
  Channel,
  Video,
  VideoDetail,
  Category,
  Stats,
  DownloadQueue,
  VideoListResponse,
  VideoFilters,
  AuthToken,
} from "./types";

export const API_BASE = "http://localhost:8111/api";

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response
      .json()
      .catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }
  return response.json();
}

async function handleEmptyResponse(response: Response): Promise<void> {
  if (!response.ok) {
    const error = await response
      .json()
      .catch(() => ({ detail: "Unknown error" }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }
  return;
}

async function handleLoginResponse(response: Response): Promise<AuthToken> {
  console.log(response.headers);
  const data = await response.headers.get("Authorization");
  if (!data) {
    throw new Error("No authorization token");
  }
  return { token: data };
}

let authToken = document.cookie
  .split("; ")
  .find((row) => row.startsWith("auth_token="))
  ?.split("=")[1];

export function setAuthToken(token: string) {
  authToken = token;
}

export const api = {
  users: {
    login: (username: string, password: string): Promise<AuthToken> =>
      fetch(`${API_BASE}/users/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      }).then(handleLoginResponse),
  },

  channels: {
    list: (): Promise<Channel[]> =>
      fetch(`${API_BASE}/channels`, {
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),

    create: (url: string): Promise<Channel> =>
      fetch(`${API_BASE}/channels`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `${authToken}`,
        },
        body: JSON.stringify({ url }),
      }).then(handleResponse),

    delete: (id: number): Promise<{ success: boolean }> =>
      fetch(`${API_BASE}/channels/${id}`, {
        method: "DELETE",
        headers: { Authorization: `${authToken}` },
      }).then(handleEmptyResponse),

    refresh: (
      id: number,
    ): Promise<{ success: boolean; new_videos?: number; error?: string }> =>
      fetch(`${API_BASE}/channels/${id}/refresh`, {
        method: "POST",
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),
  },

  videos: {
    list: (params: VideoFilters = {}): Promise<VideoListResponse> => {
      const query = new URLSearchParams();
      Object.entries(params).forEach(([key, value]) => {
        if (value !== null && value !== undefined) {
          query.append(key, String(value));
        }
      });
      return fetch(`${API_BASE}/videos?${query}`, {
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse);
    },

    get: (id: number): Promise<VideoDetail> =>
      fetch(`${API_BASE}/videos/${id}`, {
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),

    download: (id: number): Promise<DownloadQueue> =>
      fetch(`${API_BASE}/videos/${id}/download`, {
        method: "POST",
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),

    markWatched: (id: number): Promise<{ success: boolean }> =>
      fetch(`${API_BASE}/videos/${id}/watched`, {
        method: "POST",
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),

    getFileUrl: (id: number): string => `${API_BASE}/videos/${id}/file`,
  },

  categories: {
    list: (): Promise<Category[]> =>
      fetch(`${API_BASE}/categories`, {
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),

    create: (name: string): Promise<Category> =>
      fetch(`${API_BASE}/categories`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `${authToken}`,
        },
        body: JSON.stringify({ name }),
      }).then(handleResponse),

    update: (id: number, name: string): Promise<Category> =>
      fetch(`${API_BASE}/categories/${id}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `${authToken}`,
        },
        body: JSON.stringify({ name }),
      }).then(handleResponse),

    delete: (id: number): Promise<null> =>
      fetch(`${API_BASE}/categories/${id}`, {
        method: "DELETE",
      }).then(handleEmptyResponse),

    assignChannels: (
      id: number,
      channelIds: number[],
    ): Promise<{ success: boolean; added: number }> =>
      fetch(`${API_BASE}/categories/${id}/channels`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `${authToken}`,
        },
        body: JSON.stringify({ channel_ids: channelIds }),
      }).then(handleResponse),

    removeChannel: (categoryId: number, channelId: number): Promise<null> =>
      fetch(`${API_BASE}/categories/${categoryId}/channels/${channelId}`, {
        method: "DELETE",
        headers: { Authorization: `${authToken}` },
      }).then(handleEmptyResponse),
  },

  system: {
    stats: (): Promise<Stats> =>
      fetch(`${API_BASE}/stats`, {
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),

    refreshAll: (): Promise<{
      total: number;
      success: number;
      failed: number;
      new_videos: number;
    }> =>
      fetch(`${API_BASE}/refresh-all`, {
        method: "POST",
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),
  },

  downloads: {
    list: (): Promise<DownloadQueue[]> =>
      fetch(`${API_BASE}/downloads`, {
        headers: { Authorization: `${authToken}` },
      }).then(handleResponse),
  },
};
