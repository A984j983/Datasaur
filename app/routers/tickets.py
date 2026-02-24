from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import Ticket
from ..schemas import TicketResponse
from ..services.ai_service import analyze_text

router = APIRouter(
    prefix="/tickets",
    tags=["Tickets"]
)

@router.post("/test-gemini")
def test_gemini():
    return analyze_text("Hello, I would like to clarify how to change my email address in my profile")

@router.get("/", response_model=List[TicketResponse])
def get_tickets(db: Session = Depends(get_db)):
    return db.query(Ticket).limit(50).all()


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return ticket
from ..services.ai_service import analyze_text


@router.post("/test-ai")
def test_ai():
    result = analyze_text("Hello, I would like to clarify how to change my email address in my profile")
    return {"ai_response": result}

from ..services.geocode_service import fill_office_coordinates


@router.post("/geocode-offices")
def geocode_offices(db: Session = Depends(get_db)):
    fill_office_coordinates(db)
    return {"message": "Geocoding completed"}