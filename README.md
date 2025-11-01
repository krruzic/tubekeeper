# TubeKeeper: YouTube Metadata Indexer

A self-hosted web application that indexes YouTube channel metadata without downloading videos. Subscribe to channels, browse videos organized by custom categories, and watch via embedded players. Videos can optionally be downloaded on demand.

## Features

- Subscribe to YouTube channels and automatically index video metadata
- Organize channels into custom categories
- Browse videos in a grid layout with thumbnails and metadata
- Watch videos via embedded YouTube player
- Download videos on demand via yt-dlp
- Extract and display comments
- Background worker for automatic channel refresh
- Responsive design for desktop and mobile

## Tech Stack

- Backend: Python, Litestar, SQLAlchemy, yt-dlp
- Frontend: React, Vite, Tailwind CSS
- Database: SQLite
- Deployment: Docker Compose with Nginx

## Quick Start

### Using Docker Compose (Recommended)

1. Clone the repository
2. Create environment file:
   ```bash
   cp .env.example .env
   ```
3. Start the application:
   ```bash
   docker-compose up -d
   ```
4. Access the application at http://localhost

### Manual Setup

#### Backend

1. Install Poetry:
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. Install dependencies
   ```bash
   poetry install
   ```

3. Create data directories:
   ```bash
   mkdir -p data/media
   ```

4. Start the backend server:
   ```bash
   poetry run python src/tubekeeper_api/main.py
   ```

5. In a separate terminal, start the background worker:
   ```bash
   poetry run python src/backend/run_worker.py
   ```

#### Frontend

1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```

2. Start the development server:
   ```bash
   npm run dev
   ```

3. Access the application at http://localhost:3000

## Configuration

Environment variables (see .env.example):

- `DATABASE_PATH`: SQLite database location (default: ./data/youtube_indexer.db)
- `MEDIA_PATH`: Directory for downloaded videos (default: ./data/media)
- `REFRESH_INTERVAL`: Minutes between automatic channel refreshes (default: 360)
- `MAX_COMMENTS_PER_VIDEO`: Limit on comments to index (default: 100)
- `DOWNLOAD_QUALITY`: yt-dlp format selector (default: bestvideo+bestaudio/best)
- `PORT`: Backend server port (default: 8000)

## Usage

### Adding Channels

1. Click the "+" button next to "Channels" in the sidebar
2. Enter a YouTube channel URL
3. Click "Add"

The application will automatically index all videos from the channel.

### Creating Categories

1. Click the "+" button next to "Categories" in the sidebar
2. Enter a category name
3. Click "Add"

### Organizing Channels

1. Select a category from the sidebar
2. The category view will show channels assigned to it
3. Use the API to assign channels to categories (frontend UI for this is minimal)

### Viewing Videos

1. Select "All Videos", a category, or a channel from the sidebar
2. Videos will be displayed in a grid
3. Click a video thumbnail to open the video modal

### Downloading Videos

1. Open a video in the modal
2. Click the "Download" button
3. The video will be queued for download by the background worker
4. Once downloaded, the video will play from local storage instead of YouTube

## API Endpoints

See the design specification for complete API documentation. Key endpoints:

- `POST /api/channels` - Add channel
- `GET /api/channels` - List channels
- `GET /api/videos` - List videos with filters
- `GET /api/videos/{id}` - Get video details
- `POST /api/videos/{id}/download` - Queue download
- `POST /api/categories` - Create category
- `GET /api/stats` - System statistics

## Development

### Project Structure

```
tubekeeper/
├── backend
│   ├── poetry.lock
│   ├── pyproject.toml
│   ├── README.md
│   └── src
│       └── tubekeeper_api
│           ├── database.py # Database configuration
│           ├── main.py # Application entry point
│           ├── models.py # SQLAlchemy models
│           ├── routes/ # API routes
│           ├── run_worker.py
│           ├── schemas.py # Pydantic schemas
│           ├── services/ # Business logic
│           ├── settings.py # Application settings from environment variables
│           ├── worker.py # Background worker for downloading videos
│           └── youtube_extractor.py # yt-dlp wrapper
├── frontend
│   ├── index.html
│   ├── package.json
│   ├── src
│   │   ├── api.ts # API client
│   │   ├── App.tsx # Main component
│   │   ├── components/ # React components
│   │   ├── main.tsx # Entry point
│   │   └── types.ts
│   ├── tsconfig.json
│   └── tsconfig.node.json
├── docker-compose.yml
├── Dockerfile
└── nginx.conf
```

### Building for Production

1. Build the Docker image:
   ```bash
   docker-compose build
   ```

2. Start the services:
   ```bash
   docker-compose up -d
   ```
