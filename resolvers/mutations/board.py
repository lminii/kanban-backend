import strawberry
from typing import Optional, List
from strawberry.types import Info

from auth import require_board_owner
from models import BoardModel, ColumnModel, CardModel
from utils.serialize import to_board_type
from gql.types import Board


@strawberry.type
class BoardMutation:
    @strawberry.mutation
    def create_board(
        self,
        info: Info,
        title: str,
        owner_id: str,
        description: Optional[str] = None,
        color: Optional[str] = None,
        is_favorite: Optional[bool] = False,
        is_archived: Optional[bool] = False,
        tags: Optional[List[str]] = None,
    ) -> Board:
        favorite = is_favorite if is_favorite is not None else False
        archived = is_archived if is_archived is not None else False
        b = BoardModel.create(
            title=title,
            owner_id=info.context["user_id"],
            description=description,
            color=color,
            is_favorite=favorite,
            is_archived=archived,
            tags=tags,
        )
        return to_board_type(b)

    @strawberry.mutation
    def update_board(
        self,
        info: Info,
        board_id: strawberry.ID,
        title: Optional[str] = None,
        description: Optional[str] = None,
        color: Optional[str] = None,
        is_favorite: Optional[bool] = None,
        is_archived: Optional[bool] = None,
        tags: Optional[List[str]] = None,
    ) -> Board:
        b = BoardModel.by_id(str(board_id))
        if not b:
            raise Exception("Board not found")
        require_board_owner(info, b)

        input_data = {
            "title": title,
            "description": description,
            "color": color,
            "is_favorite": is_favorite,
            "is_archived": is_archived,
            "tags": tags,
        }

        # Drop None values only
        data = {k: v for k, v in input_data.items() if v is not None}

        updated = BoardModel.update_fields(b["_id"], data)
        if not updated:
            raise Exception("Failed to update board")
        return to_board_type(updated)

    @strawberry.mutation
    def invite_member(self, info: Info, board_id: strawberry.ID, member_user_id: str) -> Board:
        b = BoardModel.by_id(str(board_id))
        if not b:
            raise Exception("Board not found")
        require_board_owner(info, b)
        updated = BoardModel.add_member(str(board_id), member_user_id)
        if not updated:
            raise Exception("Failed to invite member by id")
        return to_board_type(updated)

    @strawberry.mutation
    def invite_member_email(self, info: Info, board_id: strawberry.ID, member_email: str) -> Board:
        b = BoardModel.by_id(str(board_id))
        if not b:
            raise Exception("Board not found")
        require_board_owner(info, b)
        updated = BoardModel.add_member_email(str(board_id), member_email)
        if not updated:
            raise Exception("Failed to invite member by email")
        return to_board_type(updated)

    @strawberry.mutation
    def delete_board(self, info: Info, board_id: strawberry.ID) -> bool:
        b = BoardModel.by_id(str(board_id))
        if not b:
            return False
        require_board_owner(info, b)

        cols = ColumnModel.list_for_board(b["_id"])
        for col in cols:
            CardModel.delete_in_column(col["_id"])
        ColumnModel.delete_for_board(b["_id"])
        BoardModel.delete(b["_id"])
        return True
