# resolvers/queries/card.py
import strawberry
from typing import List, Optional
from strawberry.types import Info
from auth import require_board_access
from models.board import BoardModel
from models.card import CardModel
from utils.serialize import to_card_type
from gql.types import Card

@strawberry.type
class CardQuery:
    @strawberry.field
    def get_cards(self, info: Info, user_id: str, board_id: Optional[str] = None) -> List[Card]:
        context_user_id = info.context["user_id"]
        if user_id != context_user_id:
            raise Exception("Forbidden")
        if board_id:
            b = BoardModel.by_id(str(board_id))
            if not b:
                raise Exception("Board not found")
            require_board_access(info, b)
            docs = CardModel.list_for_user(user_id=context_user_id, board_id=board_id)
        else:
            board_oids = [b["_id"] for b in BoardModel.list_for_user(context_user_id)]
            docs = CardModel.list_for_boards(board_oids)
        return [to_card_type(doc) for doc in docs]