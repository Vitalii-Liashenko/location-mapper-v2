import uvicorn
from fastapi import FastAPI

from location_mapper.config import get_settings

app = FastAPI(title="location-mapper")


@app.get("/ping")
def ping() -> dict[str, str]:
    return {"status": "ok"}


def run() -> None:
    uvicorn.run(app, host="127.0.0.1", port=get_settings().app_port)
