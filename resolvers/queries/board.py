# resolvers/queries/board.py
import strawberry
from typing import List, Optional
from strawberry.types import Info

from auth import require_board_access
from models import BoardModel
from utils.serialize import to_board_type, to_board_types
from gql.types import Board  

@strawberry.type
class BoardQuery:
    @strawberry.field
    def boards(self, info: Info, user_id: str) -> List[Board]:
        context_user_id = info.context["user_id"]
        if user_id != context_user_id:
            raise Exception("Forbidden")
        docs = BoardModel.list_for_user(context_user_id)
        return to_board_types(docs)

    @strawberry.field
    def board(self, info: Info, board_id: strawberry.ID) -> Optional[Board]:
        b = BoardModel.by_id(str(board_id))
        if not b:
            return None
        require_board_access(info, b)
        return to_board_type(b)
