from datetime import timedelta

from litestar.connection import ASGIConnection
from litestar.exceptions import NotAuthorizedException
from litestar.security.jwt import JWTAuth, Token
from sqlalchemy.ext.asyncio import AsyncSession

from tubekeeper_api.database import AsyncSessionLocal
from tubekeeper_api.models import User
from tubekeeper_api.services.user import UserService
from tubekeeper_api.settings import settings


async def retrieve_user_from_token(token: Token, connection: ASGIConnection) -> User:
    async with AsyncSessionLocal() as db:
        user_service = await get_user_service(db)
        user = await user_service.get_user(int(token.sub))
        if not user:
            raise NotAuthorizedException("User not found")
        await db.close()
    return user


async def get_user_service(db: AsyncSession) -> UserService:
    return UserService(db)


jwt_auth = JWTAuth[User](
    retrieve_user_handler=retrieve_user_from_token,
    token_secret=settings.jwt_secret,
    default_token_expiration=timedelta(days=7),
    exclude=["schema"],
)
