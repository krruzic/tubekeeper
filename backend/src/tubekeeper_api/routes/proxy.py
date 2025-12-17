import os
from types import NoneType
from typing import List

import requests
from litestar import Controller, MediaType, delete, get, post
from litestar.config.response_cache import CACHE_FOREVER
from litestar.connection import Request
from litestar.di import Provide
from litestar.exceptions import NotFoundException
from litestar.response import File, Response
from litestar.security.jwt import Token
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.exceptions import ConflictException
from tubekeeper_api.models import User
from tubekeeper_api.schemas import ChannelCreate, ChannelResponse
from tubekeeper_api.services.channel import ChannelService
from tubekeeper_api.settings import settings
from tubekeeper_api.youtube_extractor import YouTubeExtractor


class ProxyController(Controller):
    path = "/api/proxy"

    @get("/channel", cache=CACHE_FOREVER, exclude_from_auth=True)
    async def channel_icon(self, icon: str) -> Response:
        # fetch icon from youtube
        icon_url = icon
        response = requests.get(icon_url, timeout=5)
        if response.status_code != 200:
            print(
                f"ProxyController.channel_icon: Failed to fetch {icon_url}",
                response.status_code,
            )
            raise NotFoundException()

        headers = {
            "Content-Type": response.headers["Content-Type"],
            "Content-Length": response.headers["Content-Length"],
            "Content-Disposition": f"inline; filename={icon}.png",
        }
        return Response(response.content, headers=headers, media_type="image/png")

    @get("/thumbnail", cache=CACHE_FOREVER, exclude_from_auth=True)
    async def thumbnail(self, id: str) -> Response:
        # fetch thumbnail from youtube
        thumbnail_url = id
        file_extension = thumbnail_url.split(".")[-1]
        response = requests.get(thumbnail_url, timeout=5)
        if response.status_code != 200:
            print(
                f"ProxyController.thumbnail: Failed to fetch {thumbnail_url}",
                response.status_code,
            )
            raise NotFoundException()
        headers = {
            "Content-Type": response.headers["Content-Type"],
            "Content-Length": response.headers["Content-Length"],
            "Content-Disposition": f"inline; filename={id}.{file_extension}",
        }
        if file_extension == "jpg":
            return Response(response.content, headers=headers, media_type="image/jpeg")
        elif file_extension == "png":
            return Response(response.content, headers=headers, media_type="image/png")
        elif file_extension == "webp":
            return Response(response.content, headers=headers, media_type="image/webp")
