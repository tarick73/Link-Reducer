import json
import secrets
import string
import asyncio
from typing import Annotated

import aiofiles
from fastapi import FastAPI, Form
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")


@app.get("/")
async def root(request: Request):
    return templates.TemplateResponse(
        request=request, name="main_paige.html", context={"id": id}
    )


@app.get("/{short_url}")
async def short_url_handler(short_url: str):
    async with aiofiles.open("url's.json", mode='r') as f:
        urls_data = json.loads(await f.read())
    long_url = urls_data.get(short_url)
    return RedirectResponse(long_url)


@app.post("/")
async def create_url(long_url: Annotated[str, Form()]):
    alphabet = string.ascii_letters + string.digits
    short_url = ''.join(secrets.choice(alphabet) for _ in range(6))

    async with aiofiles.open("url's.json", mode='r') as f:
        urls_data = json.loads(await f.read())

    urls_data[short_url] = long_url

    async with aiofiles.open("url's.json", mode='w') as f:
        await f.write(json.dumps(urls_data, indent=4))
    return {"long_url": long_url, "short_url": short_url}
