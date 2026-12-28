"""Сборка и доставка пакетов: выбор темы → тексты → слайды → Telegram."""
from __future__ import annotations

import html
import json
from pathlib import Path
import logging
import zipfile
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import update

from . import db, drive, editor, feed, ingest, instagram, people, reels, render, score, sheets, telegram, threads, tts, writer
from .models import PostPackage, ReelPackage
from .settings import chat_id, settings

log = logging.getLogger(__name__)
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа",
          "сентября", "октября", "ноября", "декабря"]


def today() -> date:
    return datetime.now(ZoneInfo(settings.timezone)).date()


def slot_datetime(post: dict) -> datetime:
    """Время слота поста в часовом поясе завода (09:00 или 19:30 из rubrics.yaml)."""
    hh, mm = writer.load_yaml("rubrics.yaml")["slot_times"][post["slot"]].split(":")
    d = date.fromisoformat(post["slot_date"])
    return datetime(d.year, d.month, d.day, int(hh), int(mm), tzinfo=ZoneInfo(settings.timezone))


REEL_THRESHOLD = 18      # порог чек-листа «Ремесла Reels» (из 24)


def write_reviewed_reel(post: dict, item: dict | None, feedback, previous, plan):
    """Сценарий → редактор сценария → при слабом хуке, расползшейся истории или рубленой озвучке
    одно переписывание. Возвращает (сценарий, оценку редактора или None)."""
    draft = writer.write_reel(post["rubric"], item, feedback=feedback, previous=previous, plan=plan)
    if not settings.editor_enabled:
        return draft, None
    source = f"{item['title']}\n{item.get('summary') or ''}" if item else ""
    try:
        review = editor.review_reel(draft, source)
        chop = editor.choppy(draft)
        if review.verdict == "rewrite" or review.checklist_score < REEL_THRESHOLD or chop:
            notes = list(feedback or []) + review.problems + ([chop] if chop else []) + [
                f"Хук слабый ({review.hook_score}/10). Сильнее, например: «{review.best_hook}»."]
            draft = writer.write_reel(post["rubric"], item, feedback=notes, previous=draft.model_dump(), plan=plan)
            review = editor.review_reel(draft, source)
        return draft, review
    except Exception as exc:
        log.warning("Редактор сценария не отработал: %s", exc)
        return draft, None


def resolve_rubric(key: str) -> str:
    rubrics = writer.load_yaml("rubrics.yaml")["rubrics"]
    r = rubrics[key]
    if r["source"] == "drive" and not drive.enabled():   # Drive не подключён — запасная рубрика
        return r.get("fallback", "science")
    return key


def choose_item(rubric_key: str, exclude_ids: set[int] = frozenset()) -> dict | None:
    r = writer.load_yaml("rubrics.yaml")["rubrics"][rubric_key]
    if r["source"] in ("brand", "drive", "ideas"):
        return None
    # Reels держится на инфографике, поэтому берём только материал с настоящей цифрой и из исследований:
    # колонка психолога без данных (как в ролике #19) даёт лишь «условную схему» и пустой ролик
    if rubric_key == "reel":
        # сначала научные журналы с цифрой: новость о вирусном видео с одной цифрой (ролик #20) данных не даёт
        # подача tillo держится на истории: сначала материалы с героем и цифрой (популярная наука с открытым
        # текстом), потом журналы с цифрой; голая аннотация без людей и деталей — последний вариант
        item = (score.pick("number", need_number=True, need_story=True)
                or score.pick("science", need_story=True)
                or score.pick("number", need_number=True, only_kind="journal")
                or score.pick("number", need_number=True) or score.pick("science"))
    else:
        item = score.pick(rubric_key, prefer_kind=r.get("prefer_kind"), need_number=rubric_key == "number")
    if item is None and rubric_key == "number":   # нет материала с цифрой — берём лучшую тему для науки
        item = score.pick("science")
    if item and item["id"] in exclude_ids:
        return None
    return item


def mark_used(item: dict | None) -> None:
    if item:
        with db.engine.begin() as c:
            c.execute(update(db.items).where(db.items.c.id == item["id"]).values(used=True))


def create_post(rubric_key: str, slot_date: date, slot: int, item: dict | None) -> int:
    with db.engine.begin() as c:
        res = c.execute(db.posts.insert().values(
            item_id=item["id"] if item else None, rubric=rubric_key, slot_date=slot_date.isoformat(),
            slot=slot, status="generating", feedback=[], created_at=db.now(), updated_at=db.now()))
        return res.inserted_primary_key[0]


def generate(post_id: int, feedback: list[str] | None = None) -> None:
    """Сгенерировать (или переделать) пакет поста и отправить его в Telegram."""
    from . import llm
    llm.CURRENT_POST = post_id          # учёт расхода API по постам
    post = db.get_post(post_id)
    item = db.get_item(post["item_id"])
    previous = post["package"] if feedback else None
    rubric = writer.load_yaml("rubrics.yaml")["rubrics"][post["rubric"]]
    name = f"{post['slot_date']}-post{post_id}"
    if rubric.get("source") == "drive":
        events = json.loads(db.kv_get(f"post_events:{post_id}", "[]"))
        pkg, issues = proofread(writer.write_courtyard(events, feedback=feedback, previous=previous))
        photos = {ph["id"]: str(drive.download(ph["id"])) for ev in events for ph in ev["photos"]}
        photo_city = {ph["id"]: ev.get("city", "") for ev in events for ph in ev["photos"]}
        used_ids = {sl.photo_ref for sl in pkg.slides if sl.type == "event"}
        cities = list(dict.fromkeys(ev.get("city") for ev in events if ev.get("city")
                                    and any(ph["id"] in used_ids for ph in ev["photos"])))
        look = feed.cover_look(post, post["rubric"])
        variants = feed.variant_looks(post, post["rubric"])
        files = render.render(pkg, rubric["title"], name, drive_photos=photos, variants=variants,
                              photo_city=photo_city, cities=cities, look=look)
        data = {**pkg.model_dump(), "format": "carousel", "pictures": {}, "events": [e["label"] for e in events],
                "no_city": sorted({e["complex"] for e in events if not e.get("city")})}
    elif rubric.get("source") == "ideas":
        pkg, issues = proofread(writer.write_ideas(date.fromisoformat(post["slot_date"]),
                                                   feedback=feedback, previous=previous))
        look = feed.cover_look(post, post["rubric"])
        variants = feed.variant_looks(post, post["rubric"])
        files = render.render(pkg, rubric["title"], name, look=look, variants=variants)
        data = {**pkg.model_dump(), "format": "carousel", "pictures": {}}
    elif rubric.get("format") == "reels" and tts.enabled():
        plan = writer.reel_plan(date.fromisoformat(post["slot_date"]), item)
        basis_id = db.kv_get(f"reel_basis:{post_id}")
        if basis_id:                       # видеоверсия одобренной карусели
            plan["basis"] = db.get_post(int(basis_id))["package"]
        for k in ("reel_format", "voice_mode", "length"):      # при переделке эксперимент не меняем
            if (previous or {}).get(k):
                plan[k] = previous[k]
        draft, review = write_reviewed_reel(post, item, feedback, previous, plan)
        if (review and review.checklist_score < REEL_THRESHOLD and not feedback and not basis_id
                and writer.load_yaml("rubrics.yaml")["rubrics"][post["rubric"]]["source"] == "rss"):
            # тема не вытянула (часто — у источника нет истории и деталей): пробуем другую, а не отдаём слабый ролик
            other = choose_item(post["rubric"], exclude_ids={item["id"]} if item else set())
            if other:
                mark_used(other)
                d2, r2 = write_reviewed_reel(post, other, feedback, None, writer.reel_plan(
                    date.fromisoformat(post["slot_date"]), other))
                if r2 and r2.checklist_score > review.checklist_score:
                    draft, review, item = d2, r2, other
                    db.update_post(post_id, item_id=other["id"])
        pkg, issues = proofread(draft)
        pictures = find_pictures(pkg, pkg.scenes)
        files = reels.render_video(pkg, rubric["title"], name, pictures=pictures, item=item)
        data = {**pkg.model_dump(), "format": "reels", "pictures": pictures,
                "review": review.model_dump() if review else None}
    else:
        pkg, issues = proofread(writer.write(post["rubric"], item, feedback=feedback, previous=previous))
        pictures = find_pictures(pkg, pkg.slides)
        media = feed.fresh_media(post, pkg)            # без повторов картинок между постами (владелец 28.12)
        look = feed.cover_look(post, post["rubric"], pkg.photo_id, media["cover_stock"])
        variants = feed.variant_looks(post, post["rubric"], pkg.photo_id, media["cover_stock"])
        files = render.render(pkg, rubric["title"], name, pictures=pictures, look=look, variants=variants,
                              slide_media=media["slides"])
        data = {**pkg.model_dump(), "format": "carousel", "pictures": pictures,
                "cover_photo_id": look.get("cover_photo_id", ""), "slide_media": media["slides"],
                "cover_stock": media["cover_stock"]}
    if data.get("format") == "carousel":
        data["cover_texture"] = look["cover_texture"]       # черновая; финальная — после «Одобрить»
        out = Path(files[0]).parent
        data["cover_variants"] = {v["cover_texture"]: str(out / f"cover-{v['cover_texture']}.png") for v in variants
                                  if (out / f"cover-{v['cover_texture']}.png").exists()}
    data["edit_issues"] = issues
    li = Path(files[0]).parent / "layout_issues.json" if files else None
    data["layout_issues"] = json.loads(li.read_text(encoding="utf-8")) if li and li.exists() else []
    db.update_post(post_id, package=data, files=[str(f) for f in files], status="generated")
    deliver(post_id)


def reel_from_carousel(carousel_id: int) -> int:
    """Reels по одобренной карусели (владелец 13.12: ни один ролик «с нуля» не прошёл согласование —
    тема и факты одобренной карусели уже проверены, новыми остаются только сценарий и монтаж)."""
    car = db.get_post(carousel_id)
    item = db.get_item(car["item_id"]) if car.get("item_id") else None
    d = max(date.fromisoformat(car["slot_date"]), today())
    pid = create_post("reel", d, 2, item)
    db.kv_set(f"reel_basis:{pid}", str(carousel_id))
    db.kv_set(f"reel_made:{carousel_id}", str(pid))
    return pid


def revisualize(post_id: int, retone: bool = False) -> None:
    """Тот же текст и голос, новый визуальный ряд и повторная отправка в Telegram."""
    from . import llm
    llm.CURRENT_POST = post_id
    post = db.get_post(post_id)
    rubric = writer.load_yaml("rubrics.yaml")["rubrics"][post["rubric"]]
    pkg = ReelPackage.model_validate(post["package"])
    if retone:                              # текст по новым правилам тона: озвучка запишется заново
        pkg, fixes = editor.voice_check(pkg)
        log.info("Пост %s: правок тона %s", post_id, len(fixes))
    item = db.get_item(post["item_id"]) if post.get("item_id") else None
    if not reels.env_flag("REELS_DIRECTOR"):      # с режиссёром визуал строится по времени слов при рендере
        pkg = writer.plan_visuals(pkg, item)
    pictures = find_pictures(pkg, pkg.scenes)
    name = f"{post['slot_date']}-post{post_id}"
    files = reels.render_video(pkg, rubric["title"], name, pictures=pictures, item=item)
    data = {**post["package"], **pkg.model_dump(), "format": "reels", "pictures": pictures}
    li = Path(files[0]).parent / "layout_issues.json"
    data["layout_issues"] = json.loads(li.read_text(encoding="utf-8")) if li.exists() else []
    db.update_post(post_id, package=data, files=[str(f) for f in files], status="generated")
    deliver(post_id)


def proofread(pkg):
    """Вычитка по тону бренда и правилам humanizer-ru (можно выключить EDITOR_ENABLED=0)."""
    if not settings.editor_enabled:
        return pkg, []
    pkg, issues = editor.edit(pkg)
    pkg, _ = editor.voice_check(pkg)       # «сказал бы так человек?» — последним, после всех правок
    pkg, _ = editor.headline_check(pkg)    # заголовки — своим проходом: у них свои шаблоны (владелец 28.12)
    return pkg, issues


def find_pictures(pkg, frames) -> dict:
    """Фото из Википедии для людей и организаций, которые стоят на слайдах/сценах person."""
    wanted = {f.person for f in frames if f.type == "person" and f.person}
    # исследователи из иллюстраций фраз Reels (kind=person) — тоже нужны их фото
    wanted |= {v.query for f in frames for v in getattr(f, "visuals", []) if v.kind == "person"}
    out = {}
    for ref in pkg.people:
        if ref.name_en not in wanted:
            continue
        pic = people.find(ref.name_en, ref.kind)
        out[ref.name_en] = pic and {"path": str(pic.path), "credit": pic.credit, "title": pic.title,
                                    "description": pic.description, "url": pic.page_url}
    return out


def _zip(files: list[str], name: str):
    from pathlib import Path
    paths = [Path(f) for f in files]
    zpath = paths[0].parent / f"{name}.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for p in paths:
            z.write(p, p.name)
    return zpath


def keyboard(post_id: int) -> list[list[dict]]:
    return [
        [{"text": "Одобрить", "callback_data": f"a:{post_id}"},
         {"text": "Переделать", "callback_data": f"r:{post_id}"}],
        [{"text": "Другая тема", "callback_data": f"n:{post_id}"},
         {"text": "Отклонить", "callback_data": f"x:{post_id}"}],
    ]


def deliver(post_id: int) -> None:
    from pathlib import Path
    post = db.get_post(post_id)
    is_reel = post["package"].get("format") == "reels"
    pkg = (ReelPackage if is_reel else PostPackage).model_validate(post["package"])
    item = db.get_item(post["item_id"])
    cfg = writer.load_yaml("rubrics.yaml")
    d = date.fromisoformat(post["slot_date"])
    when = f"{d.day} {MONTHS[d.month - 1]}, {cfg['slot_times'][post['slot']]}"
    e = html.escape
    chat = chat_id()

    if is_reel:
        video, cover = (Path(f) for f in post["files"])
        telegram.send_video(chat, video, cover)
        telegram.send_document(chat, _zip(post["files"], f"BIGLife-{post['slot_date']}-{post_id}"),
                               caption="Reels (MP4) и обложка в исходном качестве для загрузки в Instagram")
    else:
        telegram.send_album(chat, [Path(f) for f in post["files"]])
        # превью сетки — после «Одобрить», с финальной обложкой: до одобрения неизвестно, какие соседи выйдут
        telegram.send_document(chat, _zip(post["files"], f"BIGLife-{post['slot_date']}-{post_id}"),
                               caption="Слайды в исходном качестве для загрузки в Instagram")

    ig_note = ""
    if instagram.enabled():
        try:
            instagram.store_media(post_id, post["files"], is_reel)
            ig_note = ("после «Одобрить» спрошу, опубликовать Reels самому или вы выложите его руками с музыкой"
                       if is_reel else f"после «Одобрить» опубликую сам в {cfg['slot_times'][post['slot']]}")
        except Exception as exc:
            log.exception("Файлы для Instagram")
            ig_note = f"файлы не сохранились ({e(str(exc))[:150]}), опубликуйте вручную"

    head = (f"<b>Пост #{post_id} · {e(when)}</b>\n"
            f"Рубрика: {e(cfg['rubrics'][post['rubric']]['title'])}\n"
            f"Тема: {e(pkg.headline)}\n"
            + (f"Источник: <a href=\"{e(item['url'])}\">{e(item['feed'])}</a>\n" if item else ""))
    caption = (f"{pkg.caption_ru}\n\nИсточник: {pkg.source_line}\n\n"
               + " ".join(f"#{h}" for h in pkg.hashtags))
    alts = post["package"].get("alt_headlines") or []
    if alts:
        head += "Другие варианты заголовка: " + " / ".join(f"«{e(a)}»" for a in alts) + "\n"
    if not is_reel and post["package"].get("cover_variants"):
        head += "Обложка черновая: фактуру выберу после «Одобрить» по соседству с уже одобренными постами.\n"
    telegram.send_message(chat, head + "\n<b>Подпись (скопировать):</b>\n\n" + e(caption))

    thread_text = "\n\n".join(f"{i}/ {e(t)}" for i, t in enumerate(pkg.threads, 1))
    facts = "\n".join(f"• {e(f)}" for f in pkg.fact_check)
    threads_note = ("опубликуется после «Одобрить»" if threads.enabled()
                    else "Threads не подключён, опубликуйте вручную")
    rv = post["package"].get("review") or {}
    review_note = ((f"<b>Редактор сценария:</b> чек-лист {rv.get('checklist_score', '?')}/24, хук {rv.get('hook_score')}/10"
                    + ("" if rv.get("one_story") else ", история расползается")
                    + ("" if rv.get("data_driven") else ", инфографика без точных чисел") + "\n"
                    + "".join(f"• {e(p)}\n" for p in (rv.get("problems") or [])[:4]) + "\n") if is_reel and rv else "")
    variant = review_note + (f"<b>Эксперимент Reels:</b> шаблон {e(pkg.reel_format)}, "
               f"{'с голосом' if pkg.voice_mode == 'voice' else 'без голоса, музыка и текст'}, длина {e(pkg.length)}, "
               f"инфографика: {e(', '.join(sorted({s.viz.kind for s in pkg.scenes if s.viz.kind != 'none'})) or 'нет')}\n\n"
               if is_reel else "")
    extra = variant + (f"<b>Текст озвучки:</b> {e(' '.join(s.voice for s in pkg.scenes))}\n\n" if is_reel
             else f"<b>Alt-текст:</b> {e(pkg.alt_text)}\n\n")
    details = ((f"<b>Instagram:</b> {ig_note}\n\n" if ig_note else "") +
               f"<b>Қазақша:</b> {e(pkg.summary_kz)}\n\n<b>O‘zbekcha:</b> {e(pkg.summary_uz)}\n\n"
               + extra +
               f"<b>Threads ({threads_note}):</b>\n{thread_text}\n\n"
               f"<b>Проверка фактов:</b>\n{facts}")
    if post["package"].get("edit_issues"):
        details += ("\n\n<b>Вычитка: остались замечания</b>\n"
                    + "\n".join(f"• {e(x)}" for x in post["package"]["edit_issues"][:5]))
    try:
        lt = editor.lint(pkg)
        details += f"\n\n<b>Линтер текста (pishi):</b> {lt['score']}/100" + (
            "\n" + "\n".join(f"• {e(h)}" for h in lt["hits"][:4]) if lt["hits"] else "")
    except Exception:
        log.exception("Линтер pishi")
    if post["package"].get("layout_issues"):
        details += ("\n\n<b>Вёрстка: проверьте " + ("ролик" if is_reel else "слайды") + "</b>\n"
                    + "\n".join(f"• {'' if is_reel else 'слайд '}{e(x)}" for x in post["package"]["layout_issues"][:6])
                    + "\nМожно нажать «Переделать» с просьбой сократить текст.")
    if post["package"].get("no_city"):
        details += ("\n\n<b>Город не определён для ЖК:</b> " + e(", ".join(post["package"]["no_city"]))
                    + "\nЗадайте командой, например: <code>/city " + e(post["package"]["no_city"][0]) + " = Атырау</code>, "
                      "затем «Переделать».")
    if post["package"].get("events"):
        details += ("\n\n<b>Мероприятия из фотоотчётов:</b>\n" + "\n".join(f"• {e(x)}" for x in post["package"]["events"])
                    + "\nНа фото жители дворов: перед публикацией убедитесь, что у BIG Life есть согласие "
                      "на использование снимков, особенно с детьми.")
    pics = post["package"].get("pictures") or {}
    if pics:
        lines = []
        for name, pic in pics.items():
            if pic:
                lines.append(f"• {e(name)}: <a href=\"{e(pic['url'])}\">{e(pic['title'])}</a> — {e(pic['description'])}. "
                             f"Проверьте, что на фото тот самый человек.")
            else:
                lines.append(f"• {e(name)}: свободного фото не нашлось, на слайде инициал. "
                             f"Можно заменить вручную в Canva.")
        details += "\n\n<b>Фото для коллажа:</b>\n" + "\n".join(lines)
    if post["feedback"]:
        details += "\n\n<i>Учтены комментарии:</i> " + e("; ".join(post["feedback"]))
    msg_id = telegram.send_message(chat, details, keyboard=keyboard(post_id))
    db.update_post(post_id, status="sent", tg_message_id=msg_id)
    sheets.upsert(db.get_post(post_id), item)


def run_daily(day: date | None = None) -> list[int]:
    """Собрать RSS, оценить темы и подготовить посты на день по сетке рубрик."""
    day = day or today()
    ingest.run()
    score.run()
    cfg = writer.load_yaml("rubrics.yaml")
    slots = cfg["schedule"][day.isoweekday()][: settings.posts_per_day]
    if not cfg.get("reels_enabled", True):
        # Reels на паузе (владелец 13.12): только карусели и треды. Слот 20:30 просто пропускается,
        # номера слотов остальных постов не меняются — время публикации каруселей прежнее
        slots = [k if k != "reel" else None for k in slots]
    created = []
    for slot, key in enumerate(slots):
        if key is None:
            continue
        rubric_key = resolve_rubric(key)
        events = None
        if writer.load_yaml("rubrics.yaml")["rubrics"][rubric_key]["source"] == "drive":
            try:
                events = drive.to_dicts(drive.pick_events(drive.recent_events(today=day)))
            except Exception as exc:
                log.exception("Google Drive")
                events = []
                telegram.send_message(chat_id(),
                                      f"Не удалось прочитать фотоотчёты из Drive: {html.escape(str(exc))[:300]}. "
                                      "Проверьте, что папка открыта сервисному аккаунту.")
            if len(events) < 2:          # мало свежих мероприятий — ставим запасную рубрику
                rubric_key, events = writer.load_yaml("rubrics.yaml")["rubrics"][rubric_key].get("fallback", "science"), None
        item = choose_item(rubric_key)
        if item is None and writer.load_yaml("rubrics.yaml")["rubrics"][rubric_key]["source"] == "rss":
            telegram.send_message(chat_id(),
                                  f"Для рубрики «{html.escape(rubric_key)}» на {day} нет подходящих материалов.")
            continue
        mark_used(item)
        post_id = create_post(rubric_key, day, slot, item)
        if events:
            db.kv_set(f"post_events:{post_id}", json.dumps(events, ensure_ascii=False))
        try:
            generate(post_id)
            if events:
                drive.mark_used(events)
            created.append(post_id)
        except Exception as exc:
            log.exception("Пост %s не собран", post_id)
            db.update_post(post_id, status="failed")
            telegram.send_message(chat_id(),
                                  f"Пост #{post_id} не удалось собрать: {html.escape(str(exc))[:500]}")
    return created
