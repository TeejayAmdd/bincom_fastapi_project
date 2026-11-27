import os
from datetime import datetime
from typing import Annotated

from fastapi import FastAPI, Request, Form, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from database import SessionLocal

app = FastAPI(title="Bincom Election Results")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

STATE_ID = 25  # Delta State, as specified in the test


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DB = Annotated[Session, Depends(get_db)]


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/question1", response_class=HTMLResponse)
def question1_page(request: Request, db: DB, polling_unit_id: int | None = None):
    units = db.execute(text("""
        SELECT uniqueid, polling_unit_name, polling_unit_number
        FROM polling_unit
        WHERE lga_id IN (SELECT lga_id FROM lga WHERE state_id = :state)
        ORDER BY polling_unit_name
    """), {"state": STATE_ID}).mappings().all()

    selected_unit = None
    results = []
    if polling_unit_id is not None:
        selected_unit = db.execute(text("""
            SELECT uniqueid, polling_unit_name, polling_unit_number
            FROM polling_unit WHERE uniqueid = :unit_id
              AND lga_id IN (SELECT lga_id FROM lga WHERE state_id = :state)
        """), {"unit_id": polling_unit_id, "state": STATE_ID}).mappings().first()
        if selected_unit:
            results = db.execute(text("""
                SELECT party_abbreviation, SUM(party_score) AS party_score
                FROM announced_pu_results
                WHERE polling_unit_uniqueid = :unit_id
                GROUP BY party_abbreviation
                ORDER BY party_abbreviation
            """), {"unit_id": str(polling_unit_id)}).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="question1.html",
        context={"units": units, "selected_unit": selected_unit, "results": results},
    )


@app.get("/question2", response_class=HTMLResponse)
def question2_page(request: Request, db: DB, lga_id: int | None = None):
    lgas = db.execute(text("""
        SELECT lga_id, lga_name FROM lga
        WHERE state_id = :state ORDER BY lga_name
    """), {"state": STATE_ID}).mappings().all()

    selected_lga = None
    results = []
    if lga_id is not None:
        selected_lga = db.execute(text("""
            SELECT lga_id, lga_name FROM lga
            WHERE lga_id = :lga AND state_id = :state
        """), {"lga": lga_id, "state": STATE_ID}).mappings().first()
        if selected_lga:
            # Required by the test: calculate from polling-unit results,
            # NOT from announced_lga_results.
            results = db.execute(text("""
                SELECT r.party_abbreviation, SUM(r.party_score) AS total_votes
                FROM polling_unit pu
                JOIN announced_pu_results r
                  ON pu.uniqueid = r.polling_unit_uniqueid
                WHERE pu.lga_id = :lga
                GROUP BY r.party_abbreviation
                ORDER BY r.party_abbreviation
            """), {"lga": lga_id}).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="question2.html",
        context={"lgas": lgas, "selected_lga": selected_lga, "results": results},
    )


@app.get("/question3", response_class=HTMLResponse)
def question3_page(request: Request, db: DB, error: str | None = None):
    lgas = db.execute(text("""
        SELECT lga_id, lga_name FROM lga
        WHERE state_id = :state ORDER BY lga_name
    """), {"state": STATE_ID}).mappings().all()

    wards = db.execute(text("""
        SELECT ward_id, ward_name, lga_id FROM ward
        WHERE lga_id IN (SELECT lga_id FROM lga WHERE state_id = :state)
        ORDER BY ward_name
    """), {"state": STATE_ID}).mappings().all()

    parties = db.execute(text("""
        SELECT partyid, partyname FROM party ORDER BY partyid
    """)).mappings().all()

    return templates.TemplateResponse(
        request=request,
        name="question3.html",
        context={"lgas": lgas, "wards": wards, "parties": parties, "error": error},
    )


@app.post("/question3")
def create_polling_unit(
    request: Request,
    db: DB,
    polling_unit_name: Annotated[str, Form()],
    polling_unit_number: Annotated[str, Form()],
    lga_id: Annotated[int, Form()],
    ward_id: Annotated[int, Form()],
    scores: Annotated[list[int], Form()],
):
    parties = db.execute(text("""
        SELECT partyid FROM party ORDER BY partyid
    """)).scalars().all()

    # Validate location and the expected one-score-per-party input.
    valid_lga = db.execute(text("""
        SELECT lga_id FROM lga WHERE lga_id=:lga AND state_id=:state
    """), {"lga": lga_id, "state": STATE_ID}).first()
    valid_ward = db.execute(text("""
        SELECT ward_id FROM ward WHERE ward_id=:ward AND lga_id=:lga
    """), {"ward": ward_id, "lga": lga_id}).first()

    if not polling_unit_name.strip() or not polling_unit_number.strip():
        return RedirectResponse("/question3?error=Enter%20the%20polling%20unit%20name%20and%20number", status_code=303)
    if not valid_lga or not valid_ward or len(scores) != len(parties) or any(s < 0 for s in scores):
        return RedirectResponse("/question3?error=Check%20the%20LGA%2C%20ward%2C%20and%20party%20scores", status_code=303)

    try:
        with db.begin():
            db.execute(text("""
                INSERT INTO polling_unit
                    (polling_unit_id, ward_id, lga_id, polling_unit_number,
                     polling_unit_name, entered_by_user, date_entered, user_ip_address)
                VALUES
                    (0, :ward, :lga, :number, :name, :user, :now, :ip)
            """), {
                "ward": ward_id, "lga": lga_id, "number": polling_unit_number.strip(),
                "name": polling_unit_name.strip(), "user": os.getenv("APP_USER", "Bincom Test"),
                "now": datetime.now(), "ip": request.client.host if request.client else "127.0.0.1"
            })
            new_id = db.execute(text("SELECT LAST_INSERT_ID()")).scalar_one()

            for party_id, score in zip(parties, scores):
                db.execute(text("""
                    INSERT INTO announced_pu_results
                        (polling_unit_uniqueid, party_abbreviation, party_score,
                         entered_by_user, date_entered, user_ip_address)
                    VALUES (:unit, :party, :score, :user, :now, :ip)
                """), {
                    "unit": str(new_id), "party": party_id, "score": score,
                    "user": os.getenv("APP_USER", "Bincom Test"),
                    "now": datetime.now(), "ip": request.client.host if request.client else "127.0.0.1"
                })
    except Exception as exc:
        # Avoid displaying database credentials/details to the browser.
        raise HTTPException(status_code=500, detail="Could not save polling unit and results. Check the server terminal.") from exc

    return RedirectResponse(f"/question1?polling_unit_id={new_id}", status_code=303)
