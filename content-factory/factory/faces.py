"""Где на фото лица — чтобы текст не ложился на них (владелец 13.12: «текст налезает на лица»).

Лица находит младшая модель по уменьшенной копии снимка; ответ кэшируется по содержимому файла,
поэтому каждый снимок проверяется один раз. Не удалось проверить — считаем, что лиц нет, и текст
остаётся на обычном месте: это прежнее поведение, хуже не становится.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import logging
from pathlib import Path
from urllib.parse import unquote, urlparse

from pydantic import BaseModel, Field

log = logging.getLogger(__name__)


class Box(BaseModel):
    x0: float = Field(description="Левый край лица, доля ширины снимка 0–1")
    y0: float = Field(description="Верхний край (с волосами), доля высоты 0–1")
    x1: float = Field(description="Правый край, доля ширины 0–1")
    y1: float = Field(description="Нижний край (подбородок), доля высоты 0–1")


class Faces(BaseModel):
    faces: list[Box] = Field(description="Все различимые лица людей на снимке, включая мелкие и в профиль; нет лиц — пусто")


def _path(src: str | Path) -> Path:
    s = str(src)
    return Path(unquote(urlparse(s).path)) if s.startswith("file:") else Path(s)


def boxes(src: str | Path) -> list[Box]:
    """Лица на снимке в долях его ширины и высоты."""
    from PIL import Image
    from . import db, llm
    from .settings import env, settings
    p = _path(src)
    if env("FACES", "1") == "0" or not p.exists():
        return []
    try:
        data = p.read_bytes()
        key = "faces:" + hashlib.sha1(data).hexdigest()[:20]
        cached = db.kv_get(key)
        if cached is not None:
            return [Box(**b) for b in json.loads(cached)]
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((768, 768))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        res = llm.ask(Faces, system="Ты размечаешь фотографии для вёрстки: отмечаешь, где лица, чтобы текст их не закрывал.",
                      user=[{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                         "data": base64.b64encode(buf.getvalue()).decode()}},
                            {"type": "text", "text": "Отметь рамкой каждое лицо на снимке."}],
                      model=settings.vision_model, effort="low", max_tokens=4000)
        db.kv_set(key, json.dumps([b.model_dump() for b in res.faces]))
        return res.faces
    except Exception as exc:
        log.info("Лица на %s не найдены: %s", p.name, exc)
        return []


def frame_boxes(src: str | Path, W: int, H: int, pos_y: float = 0.5) -> list[tuple[float, float, float, float]]:
    """Лица в долях кадра W×H после object-fit: cover (снимок обрезается по центру, по вертикали — pos_y)."""
    from PIL import Image
    found = boxes(src)
    if not found:
        return []
    try:
        w, h = Image.open(_path(src)).size
    except Exception:
        return []
    k = max(W / w, H / h)
    ox, oy = (W - w * k) / 2, (H - h * k) * pos_y
    return [((b.x0 * w * k + ox) / W, (b.y0 * h * k + oy) / H, (b.x1 * w * k + ox) / W, (b.y1 * h * k + oy) / H)
            for b in found]


def overlap(fb: list[tuple], y0: float, y1: float, x0: float = 0.0, x1: float = 1.0) -> float:
    """Сколько площади лиц (в долях кадра) попадает в зону текста."""
    tot = 0.0
    for a, b, c, d in fb:
        w = max(0.0, min(c, x1) - max(a, x0))
        h = max(0.0, min(d, y1) - max(b, y0))
        tot += w * h
    return tot


def pick_zone(src: str | Path, W: int, H: int, zones: dict[str, tuple[float, float]], pos_y: float = 0.5) -> str:
    """Зона для текста, где меньше всего лиц; при равенстве — первая (обычное место)."""
    names = list(zones)
    fb = frame_boxes(src, W, H, pos_y)
    if not fb:
        return names[0]
    scores = {n: overlap(fb, *zones[n]) for n in names}
    best = min(names, key=lambda n: (scores[n] > 1e-4, scores[n], names.index(n)))
    return best
