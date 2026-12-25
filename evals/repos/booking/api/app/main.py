import os

from fastapi import FastAPI

app = FastAPI()
DATABASE_URL = os.environ["DATABASE_URL"]


@app.get("/slots")
def slots():
    return []


@app.post("/bookings/{slot_id}")
def book(slot_id: int):
    return {"slot": slot_id}
