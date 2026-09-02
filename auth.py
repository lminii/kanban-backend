from typing import Any, Dict, Optional

from clerk_backend_api import AuthenticateRequestOptions, Clerk
from starlette.requests import Request
from strawberry.types import Info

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


def require_board_access(info: Info, board_doc: Dict[str, Any]) -> None:
    """Raise unless the caller owns the board or is one of its members."""
    user_id = info.context["user_id"]
    if user_id != board_doc.get("owner_id") and user_id not in board_doc.get("members", []):
        raise Exception("Forbidden")


def require_board_owner(info: Info, board_doc: Dict[str, Any]) -> None:
    """Raise unless the caller owns the board."""
    if info.context["user_id"] != board_doc.get("owner_id"):
        raise Exception("Forbidden")
