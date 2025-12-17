import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import timedelta

from litestar import Litestar, Request, Response
from litestar.config.cors import CORSConfig
from litestar.connection import ASGIConnection
from litestar.di import Provide
from litestar.exceptions import NotAuthorizedException, NotFoundException
from litestar.security.jwt import JWTAuth, Token

from tubekeeper_api.auth import jwt_auth
from tubekeeper_api.database import engine, get_db, run_sync_migrations
from tubekeeper_api.routes.category import CategoryController
from tubekeeper_api.routes.channel import ChannelController
from tubekeeper_api.routes.proxy import ProxyController
from tubekeeper_api.routes.system import SystemController
from tubekeeper_api.routes.user import UserController
from tubekeeper_api.routes.video import DownloadController, VideoController
from tubekeeper_api.services.youtube_background_worker import youtube_worker
from tubekeeper_api.settings import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def app_lifespan(app: Litestar):
    task = asyncio.create_task(youtube_worker.start())
    yield
    youtube_worker.stop()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    await engine.dispose()


def not_found_handler(request: Request, exc: NotFoundException) -> Response:
    return Response(content={"detail": exc.detail or "Not found"}, status_code=404)


cors_config = CORSConfig(
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Authorization"],
)

app = Litestar(
    route_handlers=[
        ChannelController,
        VideoController,
        DownloadController,
        CategoryController,
        SystemController,
        UserController,
        ProxyController,
    ],
    dependencies={
        "db": Provide(get_db),
    },
    cors_config=cors_config,
    lifespan=[app_lifespan],
    exception_handlers={
        NotFoundException: not_found_handler,
    },
    middleware=[jwt_auth.middleware],
    debug=True,
)


if __name__ == "__main__":
    import uvicorn

    run_sync_migrations()

    logger.info("Starting TubeKeeper API server")
    log_config = uvicorn.config.LOGGING_CONFIG
    log_config["formatters"]["access"]["fmt"] = settings.log_format
    log_config["formatters"]["default"]["fmt"] = settings.log_format
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
