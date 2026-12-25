import os

from fastapi import FastAPI

from shop.routers import orders

app = FastAPI()
app.include_router(orders.router, prefix="/v1")

DATABASE = os.environ["DATABASE_URL"]
DEBUG = os.getenv("SHOP_DEBUG", "secret-default")


@app.get("/health")
def health():
    return {"ok": True}
