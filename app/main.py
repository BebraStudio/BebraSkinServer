from __future__ import annotations

import secrets
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.config import MAX_SKIN_BYTES, SKINS_DIR, UPLOAD_TOKEN
from app.database import get_skin, initialize_database, save_skin
from app.skin_manager import (
    SkinValidationError,
    save_skin_file,
    validate_skin,
    skin_path,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    SKINS_DIR.mkdir(parents=True, exist_ok=True)
    initialize_database()
    yield


app = FastAPI(
    title="Bebra Skin Server",
    description="Сервер пользовательских Minecraft-скинов от Bebra Studio.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "name": "Bebra Skin Server",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "Bebra Skin Server"}


@app.get("/v1/players/{player_uuid}")
async def player_skin_info(player_uuid: UUID) -> dict:
    record = get_skin(str(player_uuid))
    if record is None:
        raise HTTPException(status_code=404, detail="Для игрока ещё не загружен скин.")

    return record


@app.get("/v1/players/{player_uuid}/skin")
async def download_skin(player_uuid: UUID) -> FileResponse:
    path = skin_path(str(player_uuid))
    if not path.is_file() or get_skin(str(player_uuid)) is None:
        raise HTTPException(status_code=404, detail="Скин не найден.")

    return FileResponse(
        path,
        media_type="image/png",
        filename=f"{player_uuid}.png",
    )


@app.put("/v1/players/{player_uuid}/skin")
async def upload_skin(
    player_uuid: UUID,
    file: UploadFile = File(...),
    model: str = Form("classic"),
    authorization: str | None = Header(default=None),
) -> dict:
    if not UPLOAD_TOKEN:
        raise HTTPException(
            status_code=503,
            detail="Загрузка отключена: на сервере не настроен BEBRA_UPLOAD_TOKEN.",
        )

    expected = f"Bearer {UPLOAD_TOKEN}"
    if authorization is None or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Неверный или отсутствующий токен.")

    normalized_model = model.strip().lower()
    if normalized_model not in {"classic", "slim"}:
        raise HTTPException(status_code=422, detail="Модель должна быть classic или slim.")

    data = await file.read(MAX_SKIN_BYTES + 1)
    await file.close()

    try:
        digest, _ = validate_skin(data)
    except SkinValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    save_skin_file(str(player_uuid), data)
    record = save_skin(str(player_uuid), normalized_model, digest)
    return {"message": "Скин успешно загружен.", **record}
