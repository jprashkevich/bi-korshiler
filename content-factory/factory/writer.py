"""Генерация пакета публикации: слайды, подпись, KZ/UZ, alt-текст, тред для Threads."""
from __future__ import annotations

import json
import logging

import yaml
from pydantic import BaseModel, Field

from . import ingest, llm
from .models import PostPackage
from .settings import CONFIG_DIR, settings

log = logging.getLogger(__name__)


def load_yaml(name: str) -> dict:
    return yaml.safe_load((CONFIG_DIR / name).read_text(encoding="utf-8"))


MONTHS_NOM = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август",
              "сентябрь", "октябрь", "ноябрь", "декабрь"]


def optional_config(name: str) -> str:
    """Внешние методики (reels-craft.md, redpolitika.md, см. config/SOURCES.md): нет файла — работаем без него."""
    path = CONFIG_DIR / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def reel_system() -> str:
    craft = optional_config("reels-craft.md")
    samples = optional_config("reels-voice-samples.md")
    return (system_prompt() + REEL_RULES + (f"\n\n{craft}" if craft else "")
            + (f"\n\n{samples}" if samples else ""))


def lessons_block() -> str:
    """Уроки прошлой недели из еженедельного отчёта (insights.report): что сохраняли и пересылали."""
    from . import db
    text = db.kv_get("learnings") or ""
    return f"## Обратная связь от аудитории\n{text}\n\n" if text else ""


def system_prompt() -> str:
    from .season import today as season_today
    brand = (CONFIG_DIR / "brand.md").read_text(encoding="utf-8")
    editorial = (CONFIG_DIR / "editorial.md").read_text(encoding="utf-8")
    redpol = optional_config("redpolitika.md")
    if redpol:
        editorial += "\n\n" + redpol
    editorial += "\n\n" + (CONFIG_DIR / "headlines.md").read_text(encoding="utf-8")
    from .season import fits
    photos = [p for p in load_yaml("photos.yaml")["photos"] if fits(p)]
    catalog = "\n".join(f"- {p['id']}: {p['desc']}" for p in photos) or "- (по сезону подходящих фото нет)"
    from .render import illustrations
    available = illustrations()
    ills = "\n".join(f"- {i['id']}: {i['desc']}" for i in load_yaml("illustrations.yaml").get("illustrations", [])
                     if i["id"] in available) or "- (пока нет)"
    return f"""Ты — ведущий автор Instagram-паблика BIG Life и специалист по вирусным каруселям.
Пишешь по-русски живо и по делу: короткими фразами, но с развёрнутой мыслью.

{brand}

{editorial}

## Как устроена карусель
- Первый слайд — cover с хуком: интрига, контринтуитивный факт или узнаваемая ситуация из жизни во дворе. До 70 символов.
- Последний слайд — cta: что сделать на этой неделе, конкретно, и призыв сохранить пост или отправить соседу.
  Не красивая фраза-итог и не афоризм («книга не заменит соседа, но…», «цепочку молчания рвёт один голос»).
  eyebrow cta — текст кнопки (например «Скачайте BIG App»). Источник на слайдах не пишем: он идёт в подпись.
- Название рубрики уже стоит на обложке отдельной меткой: eyebrow обложки его не повторяет
  (пиши тип материала или интригу: «Исследование», «Эксперимент», «Цифра недели»).
- Не повторяй одну и ту же мысль на соседних слайдах и в обложке: каждый слайд добавляет новое.
- Слайд stat — ещё и слайд данных: заполни viz (dots, rings или house) теми же числами, что в title и text.
  Язык как в Reels: точка = человек. Числа — только из источника; нет точных чисел — viz.kind = none.
- Второй слайд — lead: лид из 2–3 предложений, расшифровка заголовка (title — короткая подводка, text — сам лид).
- Дальше основная часть по структуре статьи: анализ, история исследования (person, если назван человек),
  детали, вывод (statement), маленький шаг (steps). Каждый слайд развивает одну мысль до конца.
  Чередуй светлые (lead, insight, list) и цветные (statement, stat, steps) слайды.
- Один слайд insight с картинкой: свежее фото из каталога (photo_id), иллюстрация или фото из фотобанка (stock_query).
- Лимиты: заголовок слайда до 60 символов (обложка до 70). Текст слайда без картинки (lead, insight без фото,
  statement, stat) — до 280 символов, 2–3 коротких предложения. Текст на слайде с фото или иллюстрацией — до 160.
  Пункты списков и шагов до 70. Короче делай фразы, а не мысль: обрубленная мысль хуже длинной.
- Подпись к посту — полная версия статьи на 900–1800 символов: лид, анализ с деталями, вывод, шаг, призыв.
  Источник — в подписи.
- Никаких эмодзи. Кавычки «ёлочки». Без длинного тире «—»: вместо него двоеточие, запятая или новая фраза.

## Сезон
Сейчас {MONTHS_NOM[season_today().month - 1]}. Картинки, сюжеты и советы — по сезону: в каталогах ниже оставлены
только подходящие к нему фото и иллюстрации. Если подходящей нет, оставь поле пустым, а не бери летнюю.

{lessons_block()}## Каталог реальных фото BIG Life
{catalog}

## Каталог иллюстраций BIG Life (изометрия в фирменных цветах)
{ills}

## Иллюстрации, люди и коллажи
- На обложку (cover) почти всегда ставь подходящую иллюстрацию: illustration_id. Это повышает узнаваемость ленты.
- Для слайда insight выбирай что-то одно: реальное фото BIG Life (photo_id) или иллюстрацию (illustration_id).
- Для cover и каждого insight заполни stock_query: 2–5 английских слов, что должно быть на снимке по смыслу слайда
  (люди нужного пола и возраста, место, время года). Если подходящей свежей картинки нет в каталоге, фото возьмут
  из фотобанка по этому запросу. Insight без картинки остаётся текстовым — это лучше, чем повтор.
  Реальное фото — когда речь о жизни дворов, иллюстрация — когда об общей идее.
- Если в источнике назван исследователь или организация (университет, институт), добавь их в people
  и сделай один слайд person: коллаж с фото и подписью, а в заголовке — что этот человек или команда выяснили.
  Не придумывай людей; если в источнике никто не назван, people пустой и слайда person нет.
"""


NOTES_RULES = """Ты готовишь черновые заметки для автора научно-популярного паблика. Перескажи факты англоязычной
статьи по-русски сухими пунктами: кто исследовал (имена, должности, организации), где и когда, сколько людей
и сколько лет, как измеряли, все цифры с единицами, главные находки, детали историй (кто, возраст, что сделал),
смысл цитат простыми словами, оговорки авторов. Ничего не украшай, не делай выводов и не переноси английские
обороты: пиши так, как пишут быстрые заметки для себя. Не добавляй ничего, чего нет в статье."""


class FactNotes(BaseModel):
    notes: list[str] = Field(description="Факты статьи короткими русскими пунктами, без выводов и украшений")


def russian_notes(item: dict | None, article: str) -> str:
    """Англоязычный источник → русские заметки «кто, что, сколько», текст пишется уже по ним.
    Почему (владелец 13.12, разбор тона): автор, читающий английский текст, переносит его обороты —
    «делает странную штуку», «по одному компромиссу за раз». Русские источники идут как есть."""
    import re as _re
    if not item:
        return article
    src = f"{item['title']}\n{item.get('summary') or ''}\n{article or ''}"
    if len(_re.findall("[А-Яа-яЁё]", src)) >= len(_re.findall("[A-Za-z]", src)):
        return article
    try:
        res = llm.ask(FactNotes, system=NOTES_RULES, user=src[:20000], model=settings.writer_model, effort="low")
    except Exception as exc:          # без заметок пишем по оригиналу, как раньше
        log.info("Русские заметки по источнику не собраны: %s", exc)
        return article
    return ("Факты из статьи — русский пересказ; формулировки придумывай свои, оригинал не переводи дословно:\n- "
            + "\n- ".join(res.notes))


def build_user_prompt(rubric_key: str, item: dict | None, article: str, feedback: list[str],
                      previous: dict | None) -> str:
    rubric = load_yaml("rubrics.yaml")["rubrics"][rubric_key]
    parts = [f"Рубрика: {rubric['title']}. Формат: карусель из {rubric['slides']} слайдов.",
             f"Задача рубрики: {rubric['brief']}"]
    if item:
        parts.append(f"Источник: {item['feed']}\nЗаголовок: {item['title']}\nСсылка: {item['url']}")
        hook = (item.get("score_data") or {}).get("hook")
        if hook:
            parts.append(f"Идея хука от редактора (можно улучшить): {hook}")
        parts.append(f"Аннотация из RSS:\n{item.get('summary') or '—'}")
        parts.append(f"Текст статьи (может быть неполным или пустым):\n{article or '—'}")
        parts.append("Сначала найди в полном тексте детали: сколько людей, где, сколько лет, как измеряли, "
                     "что удивило авторов. Построй сюжет поста вокруг них, а не пересказывай аннотацию.")
        parts.append("Используй только факты из источника выше. Если полного текста нет, опирайся на аннотацию "
                     "и не добавляй деталей, которых там нет.")
    else:
        parts.append("Внешнего источника нет: пост о продукте BIG Life на основе описания бренда. "
                     "source_line: «BIG Life».")
    if previous and feedback:
        parts.append("Предыдущая версия поста (JSON):\n" + json.dumps(previous, ensure_ascii=False))
        parts.append("Комментарии согласующего, которые нужно учесть:\n- " + "\n- ".join(feedback))
    recent = recent_media_ids()
    if recent:
        parts.append("Эти иллюстрации и фото уже были в ленте за две недели, их не бери (повторы владелец запретил 28.12): "
                     + ", ".join(sorted(recent)) + ". Нет свежей подходящей картинки — оставь id пустым и заполни "
                     "stock_query: фото найдётся в фотобанке.")
    return "\n\n".join(parts)


def recent_media_ids() -> set[str]:
    try:
        from . import feed, llm
        return set(feed.recent_media(exclude_post=llm.CURRENT_POST))
    except Exception as exc:              # подсказка автору не должна ронять пост
        log.info("Недавние картинки не прочитаны: %s", exc)
        return set()


def write(rubric_key: str, item: dict | None, feedback: list[str] | None = None,
          previous: dict | None = None) -> PostPackage:
    article = russian_notes(item, ingest.fetch_article_text(item["url"]) if item else "")
    pkg = llm.ask(PostPackage, system=system_prompt(),
                  user=build_user_prompt(rubric_key, item, article, feedback or [], previous),
                  model=settings.writer_model, effort=settings.writer_effort)
    return normalize(pkg)


def normalize(pkg: PostPackage) -> PostPackage:
    """Мелкие правки, которые надёжнее сделать кодом: первый слайд — обложка, последний — CTA."""
    if pkg.slides and pkg.slides[0].type != "cover":
        pkg.slides[0].type = "cover"
    if pkg.slides and pkg.slides[-1].type != "cta":
        pkg.slides[-1].type = "cta"
    from .season import fits
    photo_ids = {p["id"] for p in load_yaml("photos.yaml")["photos"] if fits(p)}
    if pkg.photo_id not in photo_ids:
        pkg.photo_id = ""
    pkg.hashtags = [h.lstrip("#").replace(" ", "") for h in pkg.hashtags][:8]
    pkg.threads = [t.strip() for t in pkg.threads if t.strip()][:5]
    return pkg


REEL_RULES = """
## Как устроен сценарий Reels
Reels публикуются как пробные: сначала их видят люди, которые BIG Life не знают. Ролик должен цеплять
без знания бренда, держать до конца и вызывать желание переслать соседу.

### Одна история
- Один ролик = одно исследование, одна главная находка, одна главная цифра. Всё остальное из источника
  выбрасываешь, даже если интересно. Максимум один названный человек (автор исследования); цитаты
  знаменитостей, не связанных с исследованием, не нужны.
- Прежде чем писать сцены, сформулируй для себя: «Зритель досмотрит, чтобы узнать ___». Каждая сцена
  приближает к ответу на этот пропуск, ни одна не уводит в сторону.

### Хук (первые 2 секунды) — главное в ролике
- Придумай 5 разных хуков и запиши их в hook_options, затем поставь лучший в первую сцену.
- Сильный хук: конкретный (цифра, место, действие, узнаваемая сцена из жизни), неожиданный (противоречит
  тому, что зритель думает), понятен без контекста, до 8 слов. Он работает на зрителя: «это про меня».
- Слабый хук: общее утверждение («Соцсети изменили общение»), вопрос-заглушка («Что будет, если…»,
  «Знаете ли вы…»), миф, поданный как правда без поворота, анонс («Сейчас расскажу»).
- Голос и экран в хуке говорят одно и то же главное, но не слово в слово.

### Подача: журналистская история (референс владельца — tillo.journal)
- Хук — самое невероятное в этой истории, сразу, конкретно, с цифрой или действием: «Он ушёл жить на дно
  океана и вернулся моложе на 10 лет». Часто к хуку вторая короткая фраза-поворот: «Он ошибся.», «И вот почему.»
  (не копируй эти слова, придумывай поворот под материал).
- Дальше — история с героем: кто (учёный, участники, конкретный человек из исследования), где, когда,
  что делали, сколько людей и лет. Детали делают историю: год, город, срок, как измеряли.
- Данные — развязка истории: главная цифра появляется, когда зритель уже хочет её узнать.
- Затем смысл для нас: что это значит для жизни рядом с соседями, без морали.
- Финал — конкретная деталь или простое действие из этой истории, сказанное обычными словами («Проктор не удалил
  соцсети, просто убрал их с первого экрана»). Без красивой фразы-итога: никаких афоризмов, обобщений
  «выходит, …», «так и …», «по одному X за раз». Призыва голосом нет: «отправь соседу» — только в подписи.
- Тон спокойный, журналистский, разговорный, местами с лёгкой иронией. Рассказ о других людях в третьем лице;
  к зрителю обращаешься редко и только по делу.
- Эксперт с именем и ролью — сцена person: name_ru и role_ru, как подпись в кадре «Имя, роль».

### Экран: фото → стол-коллаж → дата-арт (формат согласован с владельцем)
Ролик собирается из кадров трёх типов (поле shot). Соседние сцены с одним shot идут одним кадром: внутри него
двигается камера и добавляются детали, поэтому метафора не рвётся. Обычный сюжет: 1–2 сцены photo (хук) →
3–5 сцен collage (история и данные) → 1–3 сцены dataart (развязка и вывод). Порядок можно менять под историю,
но тип кадра меняй не чаще 3–4 раз за ролик.
- photo — реальное фото из каталога «Фото для Reels» (photo_id) во весь кадр с медленной панорамой. Поверх
  можно viz: network (узлы и связи между людьми на фото) или house (окна по доле). Хорош для хука.
- collage — стол с карточками, камера переезжает к новой. Сцена кладёт на стол: note — бумажную заметку
  с 2–4 фактами из источника (кто, где, сколько людей, сколько лет; последняя строка может быть вопросом,
  она будет «от руки»), и/или photo_id (фото на скотче), illustration_id или person (фото учёного с подписью),
  и/или viz (карточка с данными: people, dots, donut, rings, peaks), а сцена stat — крупную цифру (title)
  с подписью (text до 60 символов). Одна-две вещи на сцену, сцена без вещей просто продолжает кадр.
- dataart — фигура на весь кадр: dandelion (одуванчик связей от двора), network, dots, rings, peaks, house.
  Соседние сцены dataart перестраивают фигуру (build → highlight → split). Хорош для развязки и финала.
- Метафора выбирается под тему, а не всегда «точка = человек»: связи — dandelion/network, доли — people/donut,
  сравнение — peaks/rings, дом и подъезд — house, время — peaks.
- Главный текст на экране — субтитры фраз озвучки в плашках; highlight — одно ключевое слово из voice сцены.
- title крупно показывается только у первой сцены (хук, до 8 слов) и у stat (сама цифра). text — только у stat.
- Фото людей в кадре только из каталога «Фото для Reels»: там нет крупных лиц и детей крупным планом.

### Иллюстрации фраз (visuals): 2–3 картинки на каждую сцену, смена каждые ~1,5 с
Поверх кадра сцены идут иллюстрации её фразы, как в монтаже tillo: зритель видит то, о чём говорит голос.
Каждой сцене дай 2–3 visuals (в сцене короче 3 секунд — 1–2), по порядку упоминания в фразе.
- Картинка буквально про эту фразу. Пол, возраст, обстановка и время года — строго как в тексте:
  история про бабушку — «elderly woman…», никогда не мужчина и не молодой волонтёр. Не знаешь, кто в кадре, —
  бери предмет или место (очки на столе, окно подъезда), а не случайного человека.
- Страна исследования — map (по-английски, «Japan»), caption — что там изучали («Япония: 2 400 пенсионеров»).
- Учёный из people — person (query = name_en), detail — роль по-русски.
- Где вышло исследование — journal: query — название журнала, caption — заголовок статьи по-русски коротко,
  detail — год. Рядом автоматически ляжет снимок страницы статьи.
- Цифра — number (query = «37%»), caption — что она значит, до 60 символов; цитата — quote, до 120 символов.
- stock — фото из фотостока: query на английском, конкретно, что в кадре («hands knitting by window, winter»),
  без крупных лиц и детей. stock_video — то же видео (движение: снег за окном, двор, лифт).
- photo / illustration — id из наших каталогов; our_video — живой план двора BIG Life, только если фраза про
  жизнь соседей во дворе.
- Сезон в запросах stock — тот, что в разделе «Сезон» задания: в холодные месяцы без летней зелени (добавь «winter» или «autumn»).
- Чередуй: в сцене не две картинки одного вида подряд, кроме stock. Числа в number — только из источника.

### Запрещённые дежурные фразы (шаблоны, которые сразу выдают нейросеть и повторяются из ролика в ролик)
«Но самое странное другое», «И вот тут учёные удивились», «Ответ в конце», «В конце скажу», «Звучит как правда, да?»,
«Сейчас расскажу», «Давай разберёмся», «Спойлер:», «Короче», «Внимание, вопрос», «Знаешь ли ты»,
любое «не просто X, а Y». Связки придумывай под конкретный материал.

### Шаблоны (reel_format задан в задании)
- myth — зритель думает одно, исследование показало другое; поворот — почему так.
- number — одна цифра-шок из источника, её смысл раскрывается через инфографику.
- experiment — что сделали с людьми, как проверяли, неожиданный результат, что повторить во дворе.
- three — три коротких находки из одного исследования, каждая со своей картинкой.

### Голос: связный рассказ, а не нарезка
- Сначала напиши озвучку целиком как один связный рассказ (как в образцах голоса ниже), потом разложи его
  по сценам: в voice сцены идёт одно-два ПОЛНЫХ предложения этого рассказа. Сцена не равна фразе.
- Предложения полные, в среднем 12–20 слов, связаны союзами («и», «но», «а», «потому что», «когда»).
  Короткая фраза-удар (1–4 слова) — не больше двух на ролик, только после длинной. Цепочка коротких
  рубленых фраз — брак.
- Устная речь: глаголы вместо существительных, без канцелярита и причастных оборотов, без перечислений
  длиннее трёх. Тон тёплый и живой, как у человека, который рассказывает историю соседу.
- Факты, цифры, имена — только из источника. Яркость — в подаче, не в выдумке.
- В озвучке без скобок, сокращений, латиницы и спецсимволов: «десять процентов», «Чикагский университет».
- music_mood: warm — тёплое, upbeat — бодрое и практичное, mystery — парадокс и интрига.
- BIG Life в голосе не упоминаем, только в подписи.

### Инфографика (обязательна: минимум 2–3 сцены с viz)
Ролик держится на анимации данных: зритель досматривает, потому что ждёт, во что сложится картинка.
- Язык: точка = человек, линия = связь. dots — облако людей, где цветом выделена доля из исследования;
  people — ряды человечков, окрашенных по доле, с крупными процентами (самое понятное для «каждый пятый»);
  network — люди и связи, одинокие — точки без линий; rings — 1–3 процента кольцами; donut — целое на части
  с числом в центре; peaks — сравнение 2–5 значений пиками с плашками процентов (до/после, разные группы);
  house — фасад дома, окна загораются по доле (для тем про дом, подъезд, соседей).
- Одна фигура перестраивается по ходу ролика: в соседних сценах та же kind с новым mode
  (build → highlight → split). Так зритель следит за одной историей, а не за набором картинок.
- Числа в groups, total и unit — только из источника или из блока «Цифры BIG Life». Если точных чисел нет,
  можно условную схему: conditional=true (на экране будет «условная схема»), но в голосе и title не называй
  выдуманных цифр.
- unit — короткая легенда («1 точка = 10 человек»), callouts — 0–2 выноски до 30 символов.
- Сцена с viz: title короткий (до 5 слов), text пустой, illustration_id пустой.
- Предпочтительная фигура дня указана в задании: используй её, если она подходит к данным.

### Длина и голос (заданы в задании — это эксперимент, держись их)
- length short — 20–28 секунд, 5–6 сцен, 55–70 слов; mid — 30–40 секунд, 7–8 сцен, 85–105 слов;
  long — 45–60 секунд, 9–10 сцен, 120–150 слов (дольше раскрываешь историю, но она всё равно одна).
- voice_mode music — голоса не будет, субтитры-плашки покажут фразы из voice: пиши их так, чтобы читались
  с экрана без звука (короткие, по 4–10 слов).
"""


MAX_REEL_WORDS = {"short": 75, "mid": 112, "long": 160}
VIZ_KINDS = ["people", "dots", "network", "donut", "peaks", "rings", "house"]      # речь ускорена до ~2,6 слова в секунду → не больше 35 секунд с паузой
REEL_FORMATS = ["myth", "number", "experiment", "three"]


def voice_words(pkg) -> int:
    return sum(len(sc.voice.split()) for sc in pkg.scenes)


FORMAT_TITLES = {"myth": "«Миф / правда»", "number": "«Цифра»", "experiment": "«Эксперимент»", "three": "«3 вещи»"}


def reel_format_for(day, item: dict | None) -> str:
    """Шаблоны по очереди по дням; «Цифра» — только если в источнике есть настоящая цифра."""
    fmt = REEL_FORMATS[day.toordinal() % len(REEL_FORMATS)]
    if fmt == "number" and not ((item or {}).get("score_data") or {}).get("has_number"):
        fmt = "myth"
    return fmt


def reel_plan(day, item: dict | None) -> dict:
    """План ролика на день. Голос и длина — A/B-эксперимент: варианты чередуются по дням,
    победителя видно в еженедельном отчёте (insights: разбивка Reels по вариантам)."""
    # номер ролика по счёту, а не номер дня: при Reels через день по номеру дня голос и длина
    # совпадали бы всю неделю, и A/B-сравнение не набиралось бы
    days = sorted(d for d, slots in load_yaml("rubrics.yaml")["schedule"].items() if "reel" in slots) or [day.isoweekday()]
    pos = days.index(day.isoweekday()) if day.isoweekday() in days else 0
    n = (day.toordinal() // 7) * len(days) + pos
    return {"reel_format": reel_format_for(day, item),
            "voice_mode": "voice" if n % 2 == 0 else "music",
            "length": ["mid", "short", "long"][(n // 2) % 3],
            "viz": VIZ_KINDS[n % len(VIZ_KINDS)]}


def biglife_numbers() -> str:
    """Цифры BIG Life для инфографики: из фотоотчётов за 30 дней + то, что владелец внёс в biglife_numbers.yaml.
    Сводка по Drive считается раз в сутки: чтение отчётов за месяц — сотни запросов и минуты."""
    from datetime import date as _date
    from . import db
    key = f"biglife_numbers:{_date.today().isoformat()}"
    cached = db.kv_get(key)
    lines = cached.split("\n") if cached else []
    if not cached:
        lines = _drive_numbers()
        db.kv_set(key, "\n".join(lines))
    lines = [x for x in lines if x]
    try:
        extra = load_yaml("biglife_numbers.yaml") or {}
        for k, v in (extra.get("numbers") or {}).items():
            if v not in (None, "", 0):
                lines.append(f"- {k}: {v}")
    except FileNotFoundError:
        pass
    return "\n".join(lines)


def _drive_numbers() -> list[str]:
    lines = []
    try:
        from . import drive
        if drive.enabled():
            evs = drive.recent_events(days=30, include_used=True)
            cities = sorted({e.city for e in evs if e.city})
            people = 0
            for e in evs:
                digits = "".join(ch for ch in str((e.report or {}).get("participants", "")) if ch.isdigit())
                people += int(digits) if digits and len(digits) < 5 else 0
            if evs:
                lines.append(f"- За последние 30 дней во дворах BIG Life прошло {len(evs)} соседских активностей "
                             f"в {len({e.complex for e in evs})} ЖК" + (f", города: {', '.join(cities)}" if cities else ""))
            if people:
                lines.append(f"- Участников по отчётам (где указано): {people}")
    except Exception as exc:     # цифры — дополнение, без Drive ролик всё равно собирается
        log.info("Цифры BIG Life из Drive не собраны: %s", exc)
    return lines


VISUAL_RULES = """Ты режиссёр монтажа Reels. Тебе дают готовый сценарий: голос (voice), хук и цифры уже согласованы.
Не меняй voice, title, text, highlight, type, people, caption и остальные тексты — верни их слово в слово.
Твоя задача — визуальный ряд по правилам разделов «Экран» и «Иллюстрации фраз»: для каждой сцены заполни shot,
photo_id, note, illustration_id, person, viz и visuals (2–3 на сцену). Числа в viz, note и number — только
из сценария и источника. Пол и возраст людей на картинках — строго как в тексте сцены."""


def plan_visuals(pkg, item: dict | None = None):
    """Визуальный ряд для готового текста (ролик #24: текст хорош, визуализации нет)."""
    from .models import ReelPackage
    import json as _json
    user = ("Сценарий (JSON):\n" + _json.dumps(pkg.model_dump(), ensure_ascii=False)
            + (f"\n\nИсточник: {item['title']}\n{item.get('summary') or ''}" if item else ""))
    from .reels import reels_photos
    cat = {p["id"]: p["desc"] for p in load_yaml("photos.yaml")["photos"]}
    user += "\n\n## Фото для Reels (photo_id)\n" + "\n".join(f"- {k}: {cat.get(k, '')}" for k in reels_photos())
    new = llm.ask(ReelPackage, system=reel_system() + "\n\n" + VISUAL_RULES, user=user,
                  model=settings.writer_model, effort=settings.writer_effort)
    out = pkg.model_copy(deep=True)
    if len(new.scenes) == len(out.scenes):        # из ответа берём только визуальные поля
        for o, n in zip(out.scenes, new.scenes):
            o.shot, o.photo_id, o.note, o.viz, o.visuals = n.shot, n.photo_id, n.note, n.viz, n.visuals
            o.illustration_id = n.illustration_id or o.illustration_id
    return out


def write_reel(rubric_key: str, item: dict | None, feedback: list[str] | None = None,
               previous: dict | None = None, reel_format: str = "myth", plan: dict | None = None):
    from .models import ReelPackage
    article = russian_notes(item, ingest.fetch_article_text(item["url"]) if item else "")
    user = build_user_prompt(rubric_key, item, article, feedback or [], previous)
    user = user.replace("Формат: карусель", "Формат: Reels-ролик, а не карусель (количество слайдов игнорируй)", 1)
    plan = plan or {"reel_format": reel_format, "voice_mode": "voice", "length": "mid", "viz": "dots"}
    if plan.get("basis"):
        # Reels из одобренной карусели (владелец 13.12): тема и факты уже проверены согласующим —
        # сценарий пересказывает их для видео, не добавляя новых фактов, цифр и людей
        b = plan["basis"]
        slides = "\n".join(f"- {s_.get('title', '')}: {s_.get('text', '')}" for s_ in b.get("slides", []))
        user += ("\n\n## Основа: одобренная карусель\nЭтот ролик — видеоверсия карусели, которую согласующий "
                 "уже одобрил. Тема, факты, цифры и люди — только отсюда, ничего нового не добавляй. Подача — "
                 f"сценарий Reels по правилам выше, не пересказ слайдов по порядку.\nЗаголовок: {b.get('headline', '')}\n"
                 f"Слайды:\n{slides}\nПодпись:\n{b.get('caption_ru', '')}\nИсточник: {b.get('source_line', '')}")
    reel_format = plan["reel_format"]
    user += (f"\n\nreel_format: {reel_format} — шаблон {FORMAT_TITLES.get(reel_format, reel_format)}."
             f"\nvoice_mode: {plan['voice_mode']}. length: {plan['length']}. "
             f"Предпочтительная фигура инфографики: {plan['viz']}.")
    from .reels import reels_photos
    rp = reels_photos()
    if rp:
        cat = {p["id"]: p["desc"] for p in load_yaml("photos.yaml")["photos"]}
        user += "\n\n## Фото для Reels (photo_id)\n" + "\n".join(f"- {k}: {cat.get(k, '')}" for k in rp)
    numbers = biglife_numbers()
    if numbers:
        user += ("\n\n## Цифры BIG Life (можно использовать в одной сцене, например в payoff или cta, "
                 "и как данные для инфографики)\n" + numbers)
    pkg = llm.ask(ReelPackage, system=reel_system(), user=user,
                  model=settings.writer_model, effort=settings.writer_effort)
    words = voice_words(pkg)
    limit = MAX_REEL_WORDS[plan["length"]]
    if words > limit:   # озвучка дороже текста: сокращаем до синтеза, а не после
        user += (f"\n\n## Сократи\nВ прошлой версии озвучка была {words} слов, это длиннее заданной длины. "
                 f"Сделай не больше {limit - 10} слов на весь ролик, смысл, факты и инфографику сохрани.")
        pkg = llm.ask(ReelPackage, system=reel_system(), user=user,
                      model=settings.writer_model, effort=settings.writer_effort)
    pkg.hashtags = pkg.hashtags[:5]          # для Reels 3–5 хэштегов (reels-craft.md)
    pkg.scenes = pkg.scenes[:12]
    pkg.reel_format, pkg.voice_mode, pkg.length = reel_format, plan["voice_mode"], plan["length"]
    if pkg.scenes and pkg.scenes[0].type != "hook":
        pkg.scenes[0].type = "hook"
    pkg.hashtags = [h.lstrip("#").replace(" ", "") for h in pkg.hashtags][:8]
    pkg.threads = [t.strip() for t in pkg.threads if t.strip()][:5]
    return pkg


COURTYARD_RULES = """
## Рубрика «Жизнь дворов»: фото-дайджест
Ниже — свежие мероприятия во дворах BIG Life: ЖК, дата, название активности и реальные фото из отчётов.
- Карусель до 12 слайдов: cover → по одному слайду event на каждое мероприятие из списка (до 10) → cta.
- Для каждого event выбери лучшее фото этого мероприятия (photo_ref = id фото из списка) и напиши
  заголовок (что происходило, живо и по-соседски) и 1–2 предложения текста.
- Опирайся на «Описание из отчёта» и фото. Число участников, место и партнёра бери только из отчёта.
  Не придумывай имена, цитаты и детали, которых нет ни в отчёте, ни на фото. Атмосферу и эмоции можно по фото.
- Имена Драйверов и организаторов из отчёта можно упомянуть с благодарностью. Имена других жителей не пиши.
  Контакты (телефоны, почты) в посты не попадают никогда.
- Фото в списке уже отсортированы: первое у каждого мероприятия — лучшее по оценке, бери его, если оно подходит.
- eyebrow для event: «ДД.ММ · Название ЖК». Город на слайд ставится автоматически, в eyebrow его не пиши.
- В заголовке обложки или подписи можно назвать города недели («Астана, Шымкент и Ташкент»), если они указаны.
  В хэштеги добавь города латиницей или кириллицей (например Астана, Шымкент), только указанные в списке.
- Для cover выбери photo_ref самого яркого фото; заголовок — общий хук недели во дворах.
- Фото для слайда должно быть чистым кадром с места. НЕ БЕРИ: записи и снимки экрана, кадры с камер видеонаблюдения,
  фото с наложенным интерфейсом (время, скорость сети, «Camera», значки приложений, рамки мессенджеров), афиши,
  документы, размытые и тёмные кадры, крупные лица детей. Если у мероприятия нет ни одного чистого кадра —
  не делай для него слайд event вообще.
- Не используй illustration_id в этой рубрике; photo_id из каталога — тоже нет.
- people пустой, слайдов person нет. source_line: «Фотоотчёты BIG Life».
"""


def write_courtyard(events: list[dict], feedback: list[str] | None = None, previous: dict | None = None):
    """Фото-дайджест по мероприятиям из Drive. Фото передаются модели как изображения."""
    import base64
    import io
    from PIL import Image
    from . import drive
    from .models import PostPackage
    content: list[dict] = [{"type": "text", "text": build_user_prompt("courtyard", None, "", feedback or [], previous)
                            .replace("Внешнего источника нет: пост о продукте BIG Life на основе описания бренда. "
                                     "source_line: «BIG Life».", "Источник — фотоотчёты ниже.")}]
    for ev in events:
        rep = ev.get("report") or {}
        info = [f"\nМероприятие: {ev['label']}" + (f" (ещё {ev['videos']} видео)" if ev.get("videos") else "")]
        info.append(f"Город: {ev.get('city') or 'не указан'}")
        for key, label in (("description", "Описание из отчёта"), ("participants", "Участников"),
                           ("initiative", "Чья инициатива"), ("place_partner", "Место / партнёр"),
                           ("team", "Команда")):
            if rep.get(key):
                info.append(f"{label}: {rep[key]}")
        content.append({"type": "text", "text": "\n".join(info)})
        for ph in ev["photos"]:
            path = drive.download(ph["id"])
            im = Image.open(path)
            im.thumbnail((768, 768))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=80)
            content.append({"type": "text", "text": f"Фото id={ph['id']}:"})
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                        "data": base64.b64encode(buf.getvalue()).decode()}})
    pkg = llm.ask(PostPackage, system=system_prompt() + COURTYARD_RULES, user=content,
                  model=settings.writer_model, effort=settings.writer_effort)
    valid = {ph["id"] for ev in events for ph in ev["photos"]}
    for sl in pkg.slides:
        if sl.photo_ref not in valid:
            sl.photo_ref = ""
    # слайд мероприятия без годного фото выбрасываем: пустая плашка хуже, чем на одно мероприятие меньше
    pkg.slides = [sl for sl in pkg.slides if not (sl.type == "event" and not sl.photo_ref)]
    if sum(sl.type == "event" for sl in pkg.slides) < 2:
        raise llm.LLMError("В отчётах недели меньше двух мероприятий с чистыми фото — дайджест не собран")
        sl.illustration_id = ""
    pkg.photo_id = ""
    pkg.people = []
    return normalize(pkg)


IDEAS_RULES = """
## Рубрика «Идеи на выходные» (выходит в пятницу утром)
- Карусель 7–8 слайдов: cover → 5–6 слайдов insight (одна идея на слайд) → cta.
- Обложка: заголовок с датами («Идеи на выходные 29–30 ноября и неделю»), illustration_id — подходящая по сезону.
- Слайд идеи: eyebrow — когда («Суббота», «Воскресенье», «В будни», «Каждый вечер»);
  title — сама идея глаголом («Устройте чаепитие на этаже»); text — как это сделать за 2–3 короткие фразы:
  с кем, сколько времени, что взять и почему это сближает. Детали конкретные, а не «отличный способ познакомиться». Для каждой идеи выбери illustration_id из каталога, если подходит.
- Идеи разные по формату: на улице и дома, для детей и для старших, на 10 минут и на вечер.
  Учитывай сезон и погоду этого месяца в Казахстане и Узбекистане, а также праздники из календаря.
- Если даны «что делали соседи на этой неделе» — одну-две идеи можно продолжить от них
  («во дворах уже катались на коньках — позовите соседей на каток»), без имён жителей.
- Если дан научный факт из ленты, его можно привести в подписи как «почему это работает», только по источнику.
- people пустой, слайдов person нет. source_line: «BIG Life» или источник научного факта, если он использован.
- В подписи — коротко все идеи списком, чтобы их можно было сохранить.
"""


def write_ideas(day, feedback: list[str] | None = None, previous: dict | None = None):
    """Пятничные идеи на выходные и следующую неделю: сезон, праздники, что делали соседи, практичная наука."""
    from datetime import timedelta
    from . import db, drive
    from .models import PostPackage
    months = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября",
              "октября", "ноября", "декабря"]
    sat, sun = day + timedelta(days=(5 - day.weekday()) % 7), day + timedelta(days=(6 - day.weekday()) % 7)
    week_end = sun + timedelta(days=7)
    fmt = lambda d: f"{d.day} {months[d.month - 1]}"
    cal = load_yaml("calendar.yaml").get("dates", {})
    occasions = []
    d = day
    while d <= week_end:
        if f"{d.month:02d}-{d.day:02d}" in cal:
            occasions.append(f"{fmt(d)}: {cal[f'{d.month:02d}-{d.day:02d}']}")
        d += timedelta(days=1)
    parts = [build_user_prompt("weekend", None, "", feedback or [], previous)
             .replace("Внешнего источника нет: пост о продукте BIG Life на основе описания бренда. "
                      "source_line: «BIG Life».", ""),
             f"Сегодня пятница, {fmt(day)}. Выходные: {fmt(sat)}–{fmt(sun)}. Следующая неделя: до {fmt(week_end)}.",
             "Поводы в эти даты: " + ("; ".join(occasions) if occasions else "нет")]
    try:   # что делали соседи — для вдохновения, без имён
        evs = drive.recent_events(days=10, include_used=True) if drive.enabled() else []
        acts = sorted({e.activity for e in evs if e.activity})[:25]
        if acts:
            parts.append("Что делали соседи во дворах BIG Life за последние 10 дней (названия активностей): "
                         + ", ".join(acts))
    except Exception as exc:
        log.info("Активности из Drive для идей недоступны: %s", exc)
    try:   # одна свежая практичная научная находка
        from . import score
        it = score.pick("practice", prefer_kind="popular")
        if it:
            parts.append(f"Научный факт недели (можно использовать в подписи): {it['title']} — "
                         f"{(it.get('summary') or '')[:500]} (источник: {it['feed']}, {it['url']})")
    except Exception as exc:
        log.info("Научный факт для идей недоступен: %s", exc)
    pkg = llm.ask(PostPackage, system=system_prompt() + IDEAS_RULES, user="\n\n".join(parts),
                  model=settings.writer_model, effort=settings.writer_effort)
    pkg.people = []
    return normalize(pkg)
