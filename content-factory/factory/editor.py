"""Вычитка пакета: тон BIG Life + правила humanizer-ru, затем детерминированная проверка запретов.

Редактор получает тексты пакета и возвращает ту же структуру. Из ответа берутся только текстовые поля,
всё служебное (типы слайдов, фото, иллюстрации, люди) остаётся от исходного пакета.
"""
from __future__ import annotations

import logging
import re

from typing import Literal

from pydantic import BaseModel, Field

from . import llm
from .models import PostPackage, ReelPackage
from .settings import CONFIG_DIR, settings

log = logging.getLogger(__name__)

# Детерминированные запреты: то, что после вычитки не должно остаться ни в одном тексте
BANNED = [
    (r"—", "длинное тире"),
    # дежурные фразы и кальки из разбора постов #43–#52 (владелец 13.12: «нечеловечески сформулированные фразы»)
    (r"(?i)магии (тут|здесь) никакой", "«магии тут никакой»"),
    (r"(?i)звучит как парадокс", "«звучит как парадокс»"),
    (r"(?i)дела[её]т с нами странную штуку", "калька «делает с нами странную штуку»"),
    (r"(?i)\bпо одному [а-яё]+ за раз\b", "калька «по одному … за раз»"),
    (r"(?i)\bв конце дня\b", "калька «в конце дня»"),
    (r"(?i)\bсделать разницу\b", "калька «сделать разницу»"),
    (r"(?i)(^|[.!?]\s+)выходит,", "связка-итог «Выходит, …»"),
    (r"\bне просто\b[^.!?]{0,60}\bа\b", "«не просто…, а…»"),
    (r"\bне только\b[^.!?]{0,60}\bно и\b", "«не только…, но и…»"),
    (r"\bв современном мире\b", "«в современном мире»"),
    (r"\bстоит отметить\b", "«стоит отметить»"),
    (r"\bважно (понимать|помнить|отметить)\b", "«важно понимать»"),
    (r"\bданн(ый|ая|ое|ые|ого|ой|ому|ым|ых)\b", "«данный»"),
    (r"\bявля(ется|ются)\b", "«является»"),
    (r"\bиграет (важную|ключевую|огромную) роль\b", "«играет роль»"),
    (r"\bраскры(ть|вает) потенциал\b", "«раскрыть потенциал»"),
    (r"\bна новый уровень\b", "«на новый уровень»"),
    (r"\bкомплексн(ый|ое) (подход|решение)\b", "«комплексный подход»"),
    (r"\bподводя итог\b", "«подводя итог»"),
    (r"(^|[.!?]\s+)Таким образом,", "«Таким образом,» в начале"),
    (r"\bдавайте разбер[её]мся\b", "«давайте разберёмся»"),
    (r"\bпогрузимся\b", "«погрузимся»"),
    (r"\bоткрыва(ет|ют) новые (горизонты|перспективы)\b", "«новые горизонты»"),
    (r"\bв связи с этим\b", "«в связи с этим»"),
    # общие определения из редакционной политики: ничего не говорят читателю, значит, можно конкретнее
    (r"\b(уникальн|культов|знаменит|креативн|элитн|изысканн|невероятн|потрясающ)\w*", "общее определение"),
    (r"\b(хочется надеяться|как известно|пожалуй)\b", "размытая оговорка"),
    # дежурные связки Reels: модель копирует их из ролика в ролик, зритель узнаёт шаблон
    (r"\b(самое странное другое|ответ в конце|в конце (скажу|расскажу)|звучит как правда|сейчас расскажу|"
     r"учёные удивились|внимание, вопрос|знаешь ли ты|спойлер)", "дежурная связка Reels"),
    (r":\s*$", "фраза оборвана на двоеточии"),
]


def texts_of(pkg) -> list[str]:
    out = [pkg.caption_ru, pkg.summary_kz, pkg.summary_uz, *pkg.threads]
    frames = pkg.slides if isinstance(pkg, PostPackage) else pkg.scenes
    for f in frames:
        out += [f.eyebrow, f.title, f.text]
        out += getattr(f, "items", []) or []
        if isinstance(pkg, ReelPackage):
            out.append(f.voice)
    if isinstance(pkg, ReelPackage):
        out.append(pkg.cover_title)
    else:
        out.append(pkg.alt_text)
    return [t for t in out if t]


LINT_CATS = ("hard", "parallel", "calque", "bureau")   # из pishi берём то, что почти всегда правка, а не вкус


def lint(pkg) -> dict:
    """Линтер pishi (factory/vendor) по текстам пакета: подсказка редактору и балл для согласующего.
    Жёстким фильтром не делаем: для коротких текстов одно попадание сильно роняет балл."""
    from .vendor.pishi_check import analyze
    res = analyze("\n".join(texts_of(pkg)))
    hits = [f"{h['hit']} («{h['context'].strip()[:60]}»)" for c in LINT_CATS for h in res["findings"].get(c, [])]
    return {"score": res["score"], "hits": hits[:12]}


def choppy(pkg) -> str:
    """Рубленая озвучка: средняя длина предложения меньше 9 слов или три коротких подряд (жалоба владельца)."""
    if not hasattr(pkg, "scenes"):
        return ""
    text = " ".join(s.voice for s in pkg.scenes)
    sents = [x for x in re.split(r"(?<=[.!?…])\s+", text) if x.strip()]
    if not sents:
        return ""
    lens = [len(x.split()) for x in sents]
    avg = sum(lens) / len(lens)
    run = max((sum(1 for _ in g) for k, g in __import__("itertools").groupby(l <= 6 for l in lens) if k), default=0)
    if avg < 9 or run >= 3:
        return (f"озвучка рубленая: в среднем {avg:.0f} слов в предложении, коротких подряд {run}. "
                "Нужен связный рассказ полными предложениями по 12–20 слов, как в образцах голоса")
    return ""


def violations(pkg) -> list[str]:
    found = [c] if (c := choppy(pkg)) else []
    for t in texts_of(pkg):
        for rx, name in BANNED:
            if re.search(rx, t, flags=re.IGNORECASE | re.MULTILINE):
                found.append(f"{name}: «{t[:70]}»")
    return found


def _merge(orig, edited):
    """Берём из вычитанной версии только тексты; структура и ссылки на медиа — от исходной."""
    data = orig.model_dump()
    new = edited.model_dump()
    for key in ("headline", "caption_ru", "summary_kz", "summary_uz", "threads", "hashtags", "source_line"):
        if new.get(key):
            data[key] = new[key]
    if "alt_text" in data and new.get("alt_text"):
        data["alt_text"] = new["alt_text"]
    if "cover_title" in data and new.get("cover_title"):
        data["cover_title"] = new["cover_title"]
    frames = "slides" if "slides" in data else "scenes"
    if len(new.get(frames, [])) != len(data[frames]):
        # раньше правки сцен в этом случае молча терялись
        log.warning("Вычитка вернула %s %s вместо %s — тексты слайдов не взяты", len(new.get(frames, [])), frames, len(data[frames]))
    if len(new.get(frames, [])) == len(data[frames]):
        for o, n in zip(data[frames], new[frames]):
            for k in ("eyebrow", "title", "text", "items", "voice"):
                if k in o and n.get(k) not in (None, "") and not (k == "items" and len(n[k]) != len(o[k])):
                    o[k] = n[k]
    return type(orig).model_validate(data)


def _fix_dashes(pkg):
    """Последняя страховка: длинное тире, которое пропустил редактор, заменяем на двоеточие/запятую."""
    def fix(s: str) -> str:
        s = re.sub(r"\s+—\s+это\b", " это", s)          # «X — это Y» → «X это Y»
        return re.sub(r"\s*—\s*", ", ", s)
    data = pkg.model_dump()

    def walk(v):
        if isinstance(v, str):
            return fix(v)
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, dict):
            return {k: (walk(x) if k not in ("photo_id", "illustration_id", "person", "photo_ref", "name_en",
                                              "accent", "type") else x) for k, x in v.items()}
        return v
    return type(pkg).model_validate(walk(data))


def edit(pkg):
    """Вычитать пакет. Возвращает (пакет, список оставшихся замечаний)."""
    import json
    brand = (CONFIG_DIR / "brand.md").read_text(encoding="utf-8")
    # полный скилл humanizer-ru + поправки бренда (они важнее): раньше здесь была только короткая выжимка
    skill = (CONFIG_DIR / "humanizer-ru.md").read_text(encoding="utf-8")
    rules = (CONFIG_DIR / "humanizer.md").read_text(encoding="utf-8")
    editorial = (CONFIG_DIR / "editorial.md").read_text(encoding="utf-8")
    redpol = CONFIG_DIR / "redpolitika.md"
    if redpol.exists():
        editorial += "\n\n" + redpol.read_text(encoding="utf-8")
    system = (f"{skill}\n\n{rules}\n\n## Голос бренда (tone of voice) — важнее правил скилла\n{brand}\n\n{editorial}")
    current = pkg
    for attempt in range(2):
        issues = violations(current)
        note = ("\n\nАвтоматическая проверка нашла запрещённое:\n- " + "\n- ".join(issues)) if issues else ""
        try:
            hints = lint(current)["hits"]
        except Exception:      # линтер — подсказка, его сбой не должен мешать вычитке
            hints = []
        if hints:
            note += ("\n\nЛинтер pishi подсвечивает (проверь, большинство стоит переписать):\n- " + "\n- ".join(hints))
        user = ("Вычитай тексты этого поста по правилам выше. Верни тот же JSON целиком, меняя только тексты. "
                "Структуру, типы слайдов, количество пунктов и все id не меняй." + note +
                "\n\n" + json.dumps(current.model_dump(), ensure_ascii=False))
        try:
            edited = llm.ask(type(pkg), system=system, user=user, model=settings.writer_model,
                             effort=settings.editor_effort, max_tokens=32000)
            current = _merge(current, edited)
        except Exception as exc:          # вычитка не должна ронять пост
            log.warning("Вычитка не удалась: %s", exc)
            break
        if not violations(current):
            break
    current = _fix_dashes(current)
    return current, violations(current)


# ---------- редактор сценария Reels ----------

class ReelReview(BaseModel):
    checklist_score: int = Field(ge=0, le=24, description="Сумма по чек-листу «Ремесла Reels» (12 пунктов по 0/1/2)")
    hook_score: int = Field(ge=1, le=10, description="Сила хука для незнакомого с брендом зрителя: 10 — невозможно пролистать")
    best_hook: str = Field(description="Лучший хук из hook_options или твой вариант, до 8 слов, если все слабые")
    one_story: bool = Field(description="Ролик рассказывает одну историю одного исследования, без лишних экспертов и тем")
    data_driven: bool = Field(description="Инфографика опирается на настоящие числа источника")
    problems: list[str] = Field(description="Конкретные проблемы: номер сцены и что не так (структура, хук, дежурные фразы, устная речь, ToV)")
    verdict: Literal["ok", "rewrite"] = Field(description="rewrite — если checklist_score < 18, ноль по блокирующему пункту, hook_score < 7 или нет одной истории")


REVIEW_RULES = """Ты шеф-редактор коротких видео и редактор humanizer-ru. Тебе дают сценарий Reels для пробного показа
людям, которые не знают бренд BIG Life. Оцени строго, как редактор, которому за досмотры платят.
Проверь:
1. Хук: конкретный, неожиданный, понятен без контекста, до 8 слов. Не общее утверждение, не вопрос-заглушка,
   не миф без поворота. Поставь hook_score честно: средний хук — 5.
2. Одна история: одно исследование, одна находка, одна главная цифра; нет лишних экспертов, цитат и побочных тем.
3. Ход: хук → почему это касается зрителя → как узнали → находка с цифрой → поворот → что делать → финал,
   который перекликается с хуком и не оборван.
4. Инфографика на настоящих числах источника (или честно помечена как условная).
5. Голос как в образцах tillo.journal: связный рассказ полными предложениями (12–20 слов, союзы), а не
   нарезка коротких фраз; рубленый ритм — серьёзная проблема. Плюс humanizer-ru: глаголы, нет канцелярита,
   кальки, «является», дежурных связок, длинного тире. Тон BIG Life: тёплый сосед плюс наука, без морали.
6. Факты только из источника.
Пиши problems конкретно: «сцена 3: …». Не переписывай сценарий сам."""


def review_reel(pkg, source: str = ""):
    """Оценка сценария до озвучки и рендера: дешевле переписать текст, чем перерендерить ролик."""
    import json
    skill = (CONFIG_DIR / "humanizer-ru.md").read_text(encoding="utf-8")
    brand = (CONFIG_DIR / "brand.md").read_text(encoding="utf-8")
    craft = (CONFIG_DIR / "reels-craft.md")
    redpol = (CONFIG_DIR / "redpolitika.md")
    samples = CONFIG_DIR / "reels-voice-samples.md"
    extra = "".join(f"\n\n{p.read_text(encoding='utf-8')}" for p in (craft, redpol, samples) if p.exists())
    system = f"{REVIEW_RULES}\n\nОценивай по чек-листу из «Ремесла Reels», если он ниже.{extra}\n\n## Голос бренда\n{brand}\n\n## Правила humanizer-ru\n{skill}"
    user = (("Источник:\n" + source[:6000] + "\n\n") if source else "") + \
        "Сценарий (JSON):\n" + json.dumps(pkg.model_dump(), ensure_ascii=False)
    # правил много (humanizer-ru + ремесло Reels): с лимитом 16k ответ обрезался на размышлениях
    return llm.ask(ReelReview, system=system, user=user, model=settings.writer_model, effort=settings.editor_effort,
                   max_tokens=32000)


# ---------- проверка «сказал бы так человек?» (владелец 13.12) ----------

class VoiceFix(BaseModel):
    original: str = Field(description="Фраза из текста дословно, символ в символ (можно часть предложения)")
    rewrite: str = Field(description="Как сказал бы живой человек: те же факты и цифры, простые слова")
    habit: Literal["афоризм", "калька", "абстракция", "дежурная", "логика"] = Field(description="Какая привычка нейросети")


class VoiceFixes(BaseModel):
    fixes: list[VoiceFix] = Field(description="Только фразы, которые так не сказал бы человек; хорошие не трогать")


def _strings(node, out: list[str]) -> None:
    if isinstance(node, str):
        if len(node) > 15:
            out.append(node)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k not in ("hashtags", "source_line", "fact_check", "summary_kz", "summary_uz", "people", "hook_options"):
                _strings(v, out)
    elif isinstance(node, list):
        for v in node:
            _strings(v, out)


def _replace(node, old: str, new: str):
    if isinstance(node, str):
        return node.replace(old, new, 1) if old in node else node
    if isinstance(node, dict):
        return {k: (v if k in ("hashtags", "source_line", "fact_check") else _replace(v, old, new)) for k, v in node.items()}
    if isinstance(node, list):
        return [_replace(v, old, new) for v in node]
    return node


def voice_check(pkg):
    """Последний проход: находит фразы, которые так не сказал бы человек, и переписывает только их.
    Почему отдельный проход, а не ещё одно правило автору: автор не замечает своих привычек (афоризмы,
    кальки с английского источника); узкая задача «найди и перепиши фразу» решается надёжнее."""
    import json
    import re as _re
    rules = (CONFIG_DIR / "voice-check.md").read_text(encoding="utf-8")
    brand = (CONFIG_DIR / "brand.md").read_text(encoding="utf-8")
    texts: list[str] = []
    _strings(pkg.model_dump(), texts)
    if not texts:
        return pkg, []
    try:
        res = llm.ask(VoiceFixes, system=f"{rules}\n\n## Голос бренда\n{brand}",
                      user="Тексты поста (JSON-список). Найди фразы, которые так не сказал бы человек:\n\n"
                           + json.dumps(texts, ensure_ascii=False),
                      model=settings.writer_model, effort=settings.editor_effort, max_tokens=16000)
    except Exception as exc:          # проверка не должна ронять пост
        log.warning("Проверка «сказал бы так человек» не удалась: %s", exc)
        return pkg, []
    data, applied = pkg.model_dump(), []
    digits = lambda t: sorted(_re.findall(r"\d+", t))
    for f in res.fixes:
        if not f.original or f.original == f.rewrite or digits(f.original) != digits(f.rewrite):
            continue                       # цифры менять нельзя — такую правку пропускаем
        if "«" in f.original and f.original.count("«") != f.rewrite.count("«"):
            continue                       # цитаты — чужие слова
        if any(_re.search(p_, f.rewrite) and not _re.search(p_, f.original) for p_, _ in BANNED):
            continue                       # правка не должна приносить запрещённое (как «Выходит, …» на #24)
        new = _replace(data, f.original, f.rewrite)
        if new == data:
            continue
        try:                               # правка, из-за которой текст вылез за лимит поля, не применяется
            type(pkg).model_validate(new)
        except Exception:
            continue
        data = new
        applied.append(f"{f.habit}: «{f.original}» → «{f.rewrite}»")
    out = type(pkg).model_validate(data)
    for a in applied:
        log.info("Тон: %s", a)
    return out, applied


# Заголовки: отдельный проход, потому что у заголовка свои шаблоны нейросети («Тема: почему X и как Y»,
# «Утверждение. Вопрос?», афоризм), а общая проверка фраз их пропускает: формально фраза грамотная
# (владелец 28.12: «в заголовках виден нейрослоп, несоответствие ToV»).
HEADLINE_BANNED = [
    (r":", "двоеточие"),
    (r"…|\.\.\.", "многоточие"),
    (r"!", "восклицательный знак"),
    (r"[.?!]\s+\S", "две фразы"),
    (r"(?i)\bпочему\b.{0,60}\bи как\b", "«почему … и как …»"),
    (r"(?i)\b(секрет|магия|магии|тайна|тайны)\b", "слово-приманка"),
    (r"(?i)\bсила\s+[а-яё]+", "«сила …»"),
    (r"(?i)\b(правда о|вот почему|меняет вс[её]|о главном|простой способ|почему это работает|вы не поверите|"
     r"никто не говорит|вс[её], что нужно знать|история о том|о котор(ом|ой|ых) вы не знали)\b", "штамп"),
    (r"(?i)\b(удивительн|невидим|волшебн)\w*", "определение-приманка"),
    (r"(?i)\bне\s+[а-яё]+,?\s+а\s+[а-яё]+", "«не X, а Y»"),
    (r"(?i)\b[а-яё]+\s*(—|-)\s*это не\b", "«X — это не …»"),
    (r"(?i)^(перестаньте|пора|не бойтесь|вам нужно|хватит)\b", "мораль-приказ"),
    (r"(?i)^как\s+[\w-]+(\s+[\w-]+)?\s+(помогает|меняет|делает|влияет|учит)\b", "калька «Как X помогает …»"),
]


def headline_flags(title: str) -> list[str]:
    return [why for p_, why in HEADLINE_BANNED + BANNED if re.search(p_, title)]


class HeadlineFix(BaseModel):
    original: str = Field(description="Заголовок дословно, как он стоит в посте")
    problem: str = Field(description="Что в нём от нейросети или против голоса бренда (одной фразой)", max_length=300)
    options: list[str] = Field(description="5 разных вариантов по правилам: факт, сцена, живой вопрос, прямая речь; "
                                           "только факты из поста; каждый одна фраза")
    best: int = Field(description="Номер лучшего варианта в options, с нуля")


class HeadlineFixes(BaseModel):
    fixes: list[HeadlineFix] = Field(description="Только заголовки, которые надо переписать; хорошие не трогать")


def headline_check(pkg):
    """Проверяет заголовки обложки и слайдов по config/headlines.md и переписывает слабые.
    Модель предлагает пять вариантов; код берёт лучший, который проходит фильтры шаблонов и лимит длины
    (сама модель свои шаблоны не видит, поэтому последнее слово за кодом)."""
    import json
    rules = (CONFIG_DIR / "headlines.md").read_text(encoding="utf-8")
    brand = (CONFIG_DIR / "brand.md").read_text(encoding="utf-8")
    slides = [s for s in getattr(pkg, "slides", []) or [] if s.title and s.type not in ("stat",)]
    if not slides:
        return pkg, []
    facts = [{"слайд": i + 1, "тип": s.type, "заголовок": s.title, "текст": s.text,
              "пункты": s.items, **({"флаги": headline_flags(s.title)} if headline_flags(s.title) else {})}
             for i, s in enumerate(pkg.slides)]
    try:
        res = llm.ask(HeadlineFixes, system=f"{rules}\n\n## Голос бренда\n{brand}",
                      user="Пост (слайды по порядку; «флаги» — что нашёл автоматический фильтр). Проверь каждый "
                           "заголовок, обложку особенно строго:\n\n" + json.dumps(facts, ensure_ascii=False)
                           + "\n\nПодпись поста (факты можно брать отсюда):\n" + pkg.caption_ru[:1800],
                      model=settings.writer_model, effort=settings.editor_effort, max_tokens=12000)
    except Exception as exc:
        log.warning("Проверка заголовков не удалась: %s", exc)
        return pkg, []
    digits_ok = set(re.findall(r"\d+", json.dumps(pkg.model_dump(), ensure_ascii=False)))
    applied = []
    for f in res.fixes:
        sl = next((s for s in slides if s.title == f.original), None)
        if not sl:
            continue
        limit = 70 if sl.type == "cover" else 60
        order = [f.best] + [i for i in range(len(f.options)) if i != f.best]
        pick = next((f.options[i] for i in order if 0 <= i < len(f.options)
                     and len(f.options[i]) <= limit and not headline_flags(f.options[i])
                     and set(re.findall(r"\d+", f.options[i])) <= digits_ok), None)
        if not pick or pick == sl.title:
            continue
        if sl.type == "cover" and hasattr(pkg, "alt_headlines"):
            rest = [o for o in f.options if o != pick and len(o) <= 70 and not headline_flags(o)]
            pkg.alt_headlines = rest[:2]
        applied.append(f"заголовок: «{sl.title}» → «{pick}» ({f.problem})")
        sl.title = pick
    for a in applied:
        log.info("Тон: %s", a)
    return pkg, applied
