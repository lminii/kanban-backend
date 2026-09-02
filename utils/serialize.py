# utils/serialize.py
from typing import Dict, Any, List, Optional
from models import ColumnModel, CardModel
from gql.types import Board, Column, Card  
from datetime import datetime
import strawberry

def to_card_type(doc: Dict[str, Any]) -> Card:
    created_at = doc["created_at"]
    updated_at = doc["updated_at"] 
    return Card(
        id=strawberry.ID(str(doc["_id"])),
        board_id=strawberry.ID(str(doc["board_id"])),
        column_id=strawberry.ID(str(doc["column_id"])),
        title=doc.get("title", ""),
        description=doc.get("description"),
        order=int(doc.get("order", 0)),
        assigned_to=doc.get("assigned_to"),
        created_at=created_at,
        updated_at=updated_at,
        due_date=doc.get("due_date"),
        completed=doc.get("completed"),
        tags=doc.get("tags", []),
    )

def to_column_type(
    doc: Dict[str, Any],
    include_cards: bool = True,
    cards: Optional[List[Card]] = None,
) -> Column:
    if cards is None:
        cards = [to_card_type(c) for c in CardModel.list_for_column(doc["_id"])] if include_cards else []
    created_at = doc["created_at"]
    updated_at = doc["updated_at"]
    return Column(
        id=strawberry.ID(str(doc["_id"])),
        board_id=strawberry.ID(str(doc["board_id"])),
        title=doc.get("title", ""),
        order=int(doc.get("order", 0)),
        description=doc.get("description"),
        start_date=doc.get("start_date"),
        end_date=doc.get("end_date"),
        status=doc.get("status"),
        created_at=created_at,
        updated_at=updated_at,
        cards=cards,
    )

def _columns_by_board(board_oids: List[Any]) -> Dict[Any, List[Column]]:
    if not board_oids:
        return {}
    cards_by_column: Dict[Any, List[Card]] = {}
    for c in CardModel.list_for_boards(board_oids):
        cards_by_column.setdefault(c["column_id"], []).append(to_card_type(c))
    grouped: Dict[Any, List[Column]] = {}
    for col in ColumnModel.list_for_boards(board_oids):
        grouped.setdefault(col["board_id"], []).append(
            to_column_type(col, cards=cards_by_column.get(col["_id"], []))
        )
    return grouped

def to_board_type(doc: Dict[str, Any], columns: Optional[List[Column]] = None) -> Board:
    cols = columns if columns is not None else _columns_by_board([doc["_id"]]).get(doc["_id"], [])
    created_at = doc["created_at"] 
    updated_at = doc["updated_at"] 
    return Board(
        id=strawberry.ID(str(doc["_id"])),
        title=doc.get("title", ""),
        owner_id=strawberry.ID(str(doc.get("owner_id"))),
        members=doc.get("members", []),
        description=doc.get("description"),
        color=doc.get("color"),
        is_favorite=bool(doc.get("is_favorite", False)),
        is_archived=bool(doc.get("is_archived", False)),
        tags=doc.get("tags", []),
        created_at=created_at,
        updated_at=updated_at,
        columns=cols,
        
    )

def to_board_types(docs: List[Dict[str, Any]]) -> List[Board]:
    grouped = _columns_by_board([d["_id"] for d in docs])
    return [to_board_type(d, columns=grouped.get(d["_id"], [])) for d in docs]

__all__ = ["to_card_type", "to_column_type", "to_board_type", "to_board_types"]
