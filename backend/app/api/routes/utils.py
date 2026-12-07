from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from pydantic.networks import EmailStr

from app.api.deps import SessionDep, get_current_active_superuser
from app.models import Message
from app.utils import generate_test_email, send_email

router = APIRouter(prefix="/utils", tags=["utils"])


@router.post(
    "/test-email/",
    dependencies=[Depends(get_current_active_superuser)],
    status_code=201,
)
def test_email(email_to: EmailStr) -> Message:
    """
    Test emails.
    """
    email_data = generate_test_email(email_to=email_to)
    send_email(
        email_to=email_to,
        subject=email_data.subject,
        html_content=email_data.html_content,
    )
    return Message(message="Test email sent")


@router.get("/health-check/")
async def health_check() -> bool:
    return True


@router.get("/readiness/")
def readiness(session: SessionDep) -> dict[str, str]:
    """Check database access and required migrated tables, without exposing details."""
    try:
        for table in ('"user"', "item", "lottery_draw", "lottery_sync_status"):
            session.execute(text(f"SELECT 1 FROM {table} LIMIT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Service unavailable") from None
    return {"status": "ready"}
