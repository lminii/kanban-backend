from typing import Optional

from clerk_backend_api import AuthenticateRequestOptions, Clerk
from starlette.requests import Request

from config import app_config

clerk = Clerk(bearer_auth=app_config.CLERK_SECRET_KEY)


async def authenticate(request: Request) -> Optional[str]:
    """Return the Clerk user id for a request, or None when it is not signed in."""
    if not app_config.CLERK_SECRET_KEY:
        return None

    state = await clerk.authenticate_request_async(
        request,
        AuthenticateRequestOptions(
            authorized_parties=app_config.CLERK_AUTHORIZED_PARTIES
        ),
    )
    if not state.is_signed_in or not state.payload:
        return None
    return state.payload.get("sub")
