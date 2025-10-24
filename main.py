import os
import secrets
import string
from typing import Annotated
from urllib.parse import urlparse

from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import motor.motor_asyncio
from pymongo.errors import DuplicateKeyError

# --- App & static/templates setup ---
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# --- Mongo connection ---
mongo_host = os.environ.get("MONGO_HOST", "localhost")
mongo_uri = os.environ.get("MONGO_URI", f"mongodb://{mongo_host}:27017")
mongo_client = motor.motor_asyncio.AsyncIOMotorClient(mongo_uri)
db = mongo_client.shortener
urls_collection = db.urls

# Create a unique index for short_url on startup (prevents collisions)
@app.on_event("startup")
async def startup() -> None:
    await urls_collection.create_index("short_url", unique=True)

# --- Helpers ---
def normalize_url(u: str) -> str:
    """Ensure URL has a scheme and a host; default to http:// if missing."""
    u = u.strip()
    parsed = urlparse(u)
    if not parsed.scheme:
        u = "http://" + u
        parsed = urlparse(u)
    if not parsed.netloc:
        raise HTTPException(status_code=400, detail="Invalid URL")
    return u

def generate_code(n: int = 6) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(n))

# --- Routes ---
@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    # Keep your existing template name so you don't have to rename files
    return templates.TemplateResponse("main_paige.html", {"request": request})

@app.post("/")
async def create_url(long_url: Annotated[str, Form()]):
    long_url = normalize_url(long_url)

    # Generate a unique short code; retry only if an extremely rare collision happens
    while True:
        short_url = generate_code(6)
        try:
            await urls_collection.insert_one(
                {"short_url": short_url, "long_url": long_url}
            )
            break
        except DuplicateKeyError:
            continue  # collision; try another code

    # Return both values (you can display these in your template via JS if you like)
    return {"long_url": long_url, "short_url": short_url}

@app.get("/{short_url}")
async def short_url_handler(short_url: str):
    doc = await urls_collection.find_one({"short_url": short_url})
    if not doc:
        raise HTTPException(status_code=404, detail="Unknown short URL")
    # 307 preserves method if someone POSTs to a short link (safer default)
    return RedirectResponse(url=doc["long_url"], status_code=307)

# Optional: run with `python main.py` during local dev
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
