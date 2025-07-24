# import uuid
# from typing import Any

# from fastapi import APIRouter, HTTPException
# from sqlmodel import func, select

# from app.api.deps import CurrentUser, SessionDep
# from app.models.models import (
#     AlertSpeedReceivers,
#     CountReceivers,
#     CountReceiversCreate,
#     AlertSpeedReceiversCreate
# )

# router = APIRouter(prefix="/receivers", tags=["receivers"])

# @router.post("/")
# async def create_receiver(
#     receiver: AlertSpeedReceivers,
#     session: SessionDep = Depends()
# ) -> CountReceivers:
#     db_receiver = AlertSpeedReceivers.(receiver)
#     session.add(db_receiver)
#     session.commit()
#     session.refresh(db_receiver)
#     return db_receiver