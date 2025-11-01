from types import NoneType
from typing import List

from litestar import Controller, delete, get, post, put
from litestar.connection import Request
from litestar.di import Provide
from litestar.exceptions import NotFoundException
from litestar.security.jwt import Token
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.exceptions import ConflictException
from tubekeeper_api.models import User
from tubekeeper_api.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    ChannelCategoryAssignment,
)
from tubekeeper_api.services.category import CategoryService


async def get_category_service(db: AsyncSession) -> CategoryService:
    return CategoryService(db)


class CategoryController(Controller):
    path = "/api/categories"
    dependencies = {"category_service": Provide(get_category_service)}

    @get()
    async def list_categories(
        self, request: Request[User, Token, NoneType], category_service: CategoryService
    ) -> List[CategoryResponse]:
        categories = await category_service.get_all_categories(user_id=request.user.id)

        return [
            CategoryResponse(
                id=category.id,
                name=category.name,
                created_date=category.created_date,
                channel_count=channel_count,
            )
            for category, channel_count in categories
        ]

    @post()
    async def create_category(
        self,
        request: Request[User, Token, NoneType],
        data: CategoryCreate,
        category_service: CategoryService,
    ) -> CategoryResponse:
        try:
            category = await category_service.create_category(
                data.name, user_id=request.user.id
            )
        except ValueError as e:
            raise ConflictException(detail=str(e))

        return CategoryResponse(
            id=category.id,
            name=category.name,
            created_date=category.created_date,
            channel_count=0,
        )

    @put("/{category_id:int}")
    async def update_category(
        self,
        request: Request[User, Token, NoneType],
        category_id: int,
        data: CategoryUpdate,
        category_service: CategoryService,
    ) -> CategoryResponse:
        try:
            category = await category_service.update_category(
                category_id, data.name, user_id=request.user.id
            )
        except ValueError as e:
            raise ConflictException(detail=str(e))

        if not category:
            raise NotFoundException(detail="Category not found")

        return CategoryResponse(
            id=category.id,
            name=category.name,
            created_date=category.created_date,
            channel_count=0,
        )

    @delete("/{category_id:int}")
    async def delete_category(
        self,
        request: Request[User, Token, NoneType],
        category_id: int,
        category_service: CategoryService,
    ) -> None:
        success = await category_service.delete_category(
            category_id, user_id=request.user.id
        )
        if not success:
            raise NotFoundException(detail="Category not found")

        return

    @post("/{category_id:int}/channels")
    async def assign_channels(
        self,
        request: Request[User, Token, NoneType],
        category_id: int,
        data: ChannelCategoryAssignment,
        category_service: CategoryService,
    ) -> dict:
        try:
            added = await category_service.assign_channels(
                category_id, data.channel_ids, user_id=request.user.id
            )
        except ValueError as e:
            raise NotFoundException(detail=str(e))

        return {"success": True, "added": added}

    @delete("/{category_id:int}/channels/{channel_id:int}")
    async def remove_channel(
        self,
        request: Request[User, Token, NoneType],
        category_id: int,
        channel_id: int,
        category_service: CategoryService,
    ) -> None:
        success = await category_service.remove_channel(
            category_id, channel_id, user_id=request.user.id
        )
        if not success:
            raise NotFoundException(detail="Assignment not found")

        return
