import os
from typing import List

from litestar import Controller, delete, get, post
from litestar.di import Provide
from litestar.exceptions import NotAuthorizedException, NotFoundException
from litestar.security.jwt import JWTAuth, Token
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.auth import jwt_auth
from tubekeeper_api.schemas import UserLogin
from tubekeeper_api.services.user import UserService


async def get_user_service(db: AsyncSession) -> UserService:
    return UserService(db)


class UserController(Controller):
    path = "/api/users"
    dependencies = {
        "user_service": Provide(get_user_service),
    }

    @post("/login", exclude_from_auth=True)
    async def login(self, data: UserLogin, user_service: UserService) -> Token:
        user = await user_service.authenticate_user(data.username, data.password)
        if not user:
            raise NotAuthorizedException(detail="Invalid username or password")

        return jwt_auth.login(str(user.id))
