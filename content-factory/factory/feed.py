"""Лента профиля как система: фактура обложки по правилу соседства и превью сетки для согласующего.

Почему правило, а не раскладка по позициям: пробные Reels не попадают в сетку, пока Instagram не переведёт
их в ленту, а посты иногда выходят вручную или пропускаются — ряды постоянно сдвигаются. Поэтому вместо
«в этой клетке всегда фото» завод смотрит на соседей: не больше двух одинаковых фактур подряд, две тёмные
(navy) никогда не рядом ни по горизонтали, ни по вертикали, а доля фото держится около четверти.
"""
from __future__ import annotations

import io
import logging
from datetime import datetime
from pathlib import Path

import httpx

from . import db, writer

log = logging.getLogger(__name__)

# основная фактура рубрики: бумага — основа ленты, фото — живые дворы, navy — цифры и продукт
PREFERRED = {"courtyard": "photo", "number": "navy", "app": "navy"}
TEX_TILE = 3                                   # колонок в сетке профиля


def _slot_key(p: dict) -> str:
    return f"{p['slot_date']}-{p['slot']}"


def recent_textures(post: dict, limit: int = 6) -> list[str]:
    """Фактуры обложек карусели, которые выйдут перед этим постом (по времени слота), новые в конце.
    Reels не считаем: пробные ролики в сетку профиля не попадают."""
    from sqlalchemy import select
    with db.engine.begin() as c:
        rows = c.execute(select(db.posts.c.id, db.posts.c.slot_date, db.posts.c.slot, db.posts.c.status,
                                db.posts.c.package)).mappings().all()
    key = _slot_key(post)
    # только одобренные: сгенерированные, но не вышедшие посты в сетку не попадут (владелец, 13.12)
    prior = [r for r in rows if r["id"] != post["id"] and r["status"] == "approved"
             and _slot_key(r) < key and (r["package"] or {}).get("format") != "reels"
             and (r["package"] or {}).get("cover_texture")]
    prior.sort(key=_slot_key)
    return [r["package"]["cover_texture"] for r in prior[-limit:]]


def choose_texture(rubric: str, recent: list[str], has_photo: bool) -> str:
    """Фактура обложки по правилу соседства."""
    want = PREFERRED.get(rubric, "paper")
    if want == "photo" and not has_photo:
        want = "paper"
    candidates = [want] + [t for t in ("paper", "photo", "navy") if t != want]

    def ok(t: str) -> bool:
        if t == "photo" and not has_photo:
            return False
        if len(recent) >= 2 and recent[-1] == recent[-2] == t:          # три одинаковых подряд
            return False
        if t == "navy" and ("navy" in recent[-1:] or (len(recent) >= TEX_TILE and recent[-TEX_TILE] == "navy")):
            return False                                                 # navy рядом по горизонтали или вертикали
        return True

    # фото держим около четверти ленты: если фото давно не было, а бумага подряд — разбавляем
    if has_photo and want == "paper" and len(recent) >= 4 and "photo" not in recent[-4:]:
        candidates = ["photo"] + [c for c in candidates if c != "photo"]
    return next((t for t in candidates if ok(t)), "paper")


def recent_media(days: int = 14, exclude_post: int | None = None) -> dict[str, str]:
    """id фото и иллюстраций из каталога, которые брали посты за последние дни: id → дата последнего раза.
    Владелец 28.12: «повторяются одни и те же иллюстрации и фотографии» — каталог маленький, а автор
    не знал, что брал вчера."""
    from datetime import timedelta
    from sqlalchemy import select
    since = (datetime.now() - timedelta(days=days)).date().isoformat()
    with db.engine.begin() as c:
        rows = c.execute(select(db.posts.c.id, db.posts.c.slot_date, db.posts.c.package)
                         .where(db.posts.c.slot_date >= since)
                         .where(db.posts.c.status.notin_(("rejected", "failed")))).mappings().all()
    out: dict[str, str] = {}
    for r in rows:
        if r["id"] == exclude_post:
            continue
        p = r["package"] or {}
        ids = [p.get("photo_id"), p.get("cover_photo_id")]
        ids += [s.get("illustration_id") for s in p.get("slides", [])] + [s.get("photo_id") for s in p.get("slides", [])]
        for i in filter(None, ids):
            out[i] = max(out.get(i, ""), r["slot_date"])
    return out


def fresh_photo_id(post: dict, wanted: str = "") -> str:
    """Фото для обложки: названное автором, если его давно не было, иначе самое давно не бравшееся."""
    from .reels import reels_photos
    photos = list(reels_photos())
    if not photos:
        return ""
    recent = recent_media(exclude_post=post.get("id"))
    if wanted in photos and wanted not in recent:
        return wanted
    import zlib
    return min(photos, key=lambda i: (recent.get(i, ""), (zlib.crc32(i.encode()) + post.get("id", 0)) % 97))


def cover_look(post: dict, rubric_key: str, photo_id: str = "", stock_uri: str = "") -> dict:
    """Всё для обложки: фактура, фото для неё, цвет рубрики. Фото — свежее: из фотобанка, если нашлось,
    иначе самое давно не бравшееся из каталога (раньше бралось по номеру поста, по кругу)."""
    from .reels import reels_photos
    rubric = writer.load_yaml("rubrics.yaml")["rubrics"][rubric_key]
    photos = reels_photos()
    pid = fresh_photo_id(post, photo_id)
    photo = stock_uri or photos.get(pid, "")
    is_drive = rubric.get("source") == "drive"
    tex = choose_texture(rubric_key, recent_textures(post), has_photo=bool(photo) or is_drive)
    return {"cover_texture": tex, "cover_photo": photo if tex == "photo" and not is_drive else "",
            "card_photo": "" if is_drive else photo,
            "cover_photo_id": "" if stock_uri else pid, "rubric_color": rubric.get("color", "sky")}


def variant_looks(post: dict, rubric_key: str, photo_id: str = "", stock_uri: str = "") -> list[dict]:
    """Обложка во всех допустимых фактурах: какую взять, решается после одобрения (finalize_cover)."""
    from .reels import reels_photos
    base = cover_look(post, rubric_key, photo_id, stock_uri)
    photo = base["cover_photo"] or stock_uri or reels_photos().get(base["cover_photo_id"], "")
    is_drive = writer.load_yaml("rubrics.yaml")["rubrics"][rubric_key].get("source") == "drive"
    out = []
    for tex in ("paper", "photo", "navy"):
        if tex == "photo" and not (photo or is_drive):
            continue
        out.append({**base, "cover_texture": tex, "cover_photo": photo if tex == "photo" and not is_drive else ""})
    return out


def finalize_cover(post: dict) -> tuple[str, list[str]] | None:
    """После «Одобрить»: фактура по правилу соседства среди уже одобренных постов и подмена первого слайда.
    None — подменять нечем (варианты не сохранились после перезапуска) или менять не нужно."""
    pkg = post["package"] or {}
    variants = pkg.get("cover_variants") or {}
    if pkg.get("format") == "reels" or not variants:
        return None
    rubric = writer.load_yaml("rubrics.yaml")["rubrics"][post["rubric"]]
    tex = choose_texture(post["rubric"], recent_textures(post), has_photo="photo" in variants)
    path = variants.get(tex)
    if not path or not Path(path).exists():        # фактуру могли не отрендерить (заголовок закрывал лицо)
        tex, path = next(((t, p) for t, p in variants.items() if Path(p).exists()), (tex, None))
    if not path or not Path(path).exists():
        log.info("Обложка %s для поста %s не найдена — остаётся черновая", tex, post["id"])
        return None
    files = list(post["files"])
    files[0] = path
    return tex, files


# ---------- превью ленты ----------

def _tile(img, w: int = 360, h: int = 480):
    from PIL import Image
    img = img.convert("RGB")
    k = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def published_thumbnails(limit: int = 8) -> list:
    """Миниатюры последних постов из сетки профиля (без пробных Reels, которых в сетке нет)."""
    from PIL import Image
    from . import instagram
    if not instagram.enabled() or not instagram.user_id():
        return []
    try:
        data = instagram._request("GET", f"{instagram.user_id()}/media", limit=limit + 6,
                                  fields="media_type,media_product_type,media_url,thumbnail_url,is_shared_to_feed")["data"]
    except Exception as exc:
        log.info("Превью ленты: миниатюры не получены: %s", exc)
        return []
    out = []
    for m in data:
        if m.get("media_product_type") == "REELS" and m.get("is_shared_to_feed") is False:
            continue
        url = m.get("thumbnail_url") or m.get("media_url")
        if not url:
            continue
        try:
            out.append(Image.open(io.BytesIO(httpx.get(url, timeout=30).content)))
        except Exception:
            continue
        if len(out) >= limit:
            break
    return out


def preview(cover: Path, out: Path) -> Path | None:
    """Сетка 3×3: новая обложка в левом верхнем углу (так её покажет профиль) и 8 последних постов."""
    from PIL import Image, ImageDraw
    thumbs = published_thumbnails(8)
    tiles = [_tile(Image.open(cover))] + [_tile(t) for t in thumbs]
    if len(tiles) < 2:
        return None
    gap, w, h = 6, 360, 480
    rows = (len(tiles) + 2) // 3
    sheet = Image.new("RGB", (3 * w + 2 * gap, rows * h + (rows - 1) * gap), "white")
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 3) * (w + gap), (i // 3) * (h + gap)))
    d = ImageDraw.Draw(sheet)
    d.rectangle([2, 2, w - 3, h - 3], outline="#ff954c", width=6)          # новый пост
    sheet.save(out, "JPEG", quality=88)
    return out


def fresh_media(post: dict, pkg) -> dict:
    """Картинки карусели без повторов: иллюстрация или фото, стоявшие в постах последних двух недель или уже
    на другом слайде этого поста, снимаются; на их место — фото из фотобанка с проверкой «по глазам», а нет
    подходящего — слайд остаётся текстовым. Возвращает {"slides": {номер слайда: uri}, "cover_stock": uri}."""
    from . import broll
    from .render import illustrations, photo_path
    recent = recent_media(exclude_post=post.get("id"))
    ills = illustrations()
    used: set[str] = set()
    slides: dict[int, str] = {}
    for i, s in enumerate(pkg.slides):
        if s.type not in ("cover", "insight"):
            continue
        iid = s.illustration_id
        if iid and (iid in recent or iid in used or iid not in ills):
            log.info("Пост %s: иллюстрация %s недавно была — снимаю", post.get("id"), iid)
            s.illustration_id = ""
        if s.illustration_id:
            used.add(s.illustration_id)
            continue
        if s.type == "cover":
            continue                                   # фото обложки подбирает cover_look
        pid = pkg.photo_id
        if pid and pid not in recent and pid not in used and photo_path(pid):
            slides[i] = photo_path(pid)
            used.add(pid)
            continue
        uri = broll.stock_for_post(s.stock_query, f"{s.title}. {s.text}"[:300], s.title)
        if uri:
            slides[i] = uri
    if pkg.photo_id and (pkg.photo_id in recent):
        pkg.photo_id = ""
    cover_stock = ""
    cover = pkg.slides[0] if pkg.slides and pkg.slides[0].type == "cover" else None
    if cover and not cover.photo_ref:
        pid = fresh_photo_id(post, pkg.photo_id)
        if not pid or pid in recent:
            cover_stock = broll.stock_for_post(cover.stock_query, f"{cover.title}"[:300], cover.title) or ""
    return {"slides": slides, "cover_stock": cover_stock}
