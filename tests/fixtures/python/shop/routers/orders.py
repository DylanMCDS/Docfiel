from fastapi import APIRouter

router = APIRouter(prefix="/orders")


@router.get("")
def list_orders():
    return []


@router.delete("/{order_id}", status_code=204)
def delete_order(order_id: int):
    return None
