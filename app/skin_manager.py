from __future__ import annotations

import hashlib
import io
import os
import uuid
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from app.config import MAX_SKIN_BYTES, SKINS_DIR


class SkinValidationError(ValueError):
    pass


def validate_skin(data: bytes) -> tuple[str, str]:
    if not data:
        raise SkinValidationError("Файл пустой.")

    if len(data) > MAX_SKIN_BYTES:
        raise SkinValidationError("Размер скина не должен превышать 1 МБ.")

    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != "PNG":
                raise SkinValidationError("Поддерживаются только PNG-файлы.")

            if image.size not in {(64, 64), (64, 32)}:
                raise SkinValidationError(
                    "Неверный размер: поддерживаются только 64×64 и 64×32."
                )

            image.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise SkinValidationError("Файл повреждён или не является корректным PNG.") from exc

    digest = hashlib.sha256(data).hexdigest()
    return digest, "classic"


def skin_path(player_uuid: str) -> Path:
    safe_uuid = str(uuid.UUID(player_uuid))
    return SKINS_DIR / f"{safe_uuid}.png"


def save_skin_file(player_uuid: str, data: bytes) -> Path:
    SKINS_DIR.mkdir(parents=True, exist_ok=True)
    destination = skin_path(player_uuid)
    temporary = destination.with_suffix(".png.tmp")

    with open(temporary, "wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())

    os.replace(temporary, destination)
    return destination
