#!/usr/bin/env python3
import json
import sys
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_REG = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W, H = 1754, 1240
MARGIN = 60

BG = (9, 12, 24)
PANEL = (18, 24, 41)
PANEL_ALT = (14, 19, 33)
HEADER = (11, 15, 27)
TEXT = (236, 240, 250)
MUTED = (143, 153, 178)
ACCENT = (221, 247, 58)
TEAL = (0, 212, 170)
PINK = (255, 77, 139)
ORANGE = (255, 122, 69)
PURPLE = (187, 134, 252)
BLUE = (77, 158, 255)
BORDER = (42, 52, 84)
SUCCESS = (77, 255, 180)
DANGER = (255, 90, 110)


def f(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def page():
    img = Image.new('RGB', (W, H), BG)
    return img, ImageDraw.Draw(img)


def rect(draw, box, fill, outline=None, width=1, radius=18):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def txt(draw, xy, text, *, size=24, fill=TEXT, bold=False, anchor='la'):
    draw.text(xy, str(text or ''), font=f(size, bold), fill=fill, anchor=anchor)


def fit(v):
    if v in (None, ''):
        return '—'
    if isinstance(v, float):
        if v.is_integer():
            return str(int(v))
        return f'{v:.1f}'
    return str(v)


def num(v):
    try:
        if v in (None, ''):
            return None
        return float(v)
    except Exception:
        return None


def trunc(v, limit):
    s = str(v or '').strip()
    return s if len(s) <= limit else s[: limit - 1] + '…'


def goal_label(goal):
    return {'loss': 'Похудение', 'gain': 'Набор массы', 'maintain': 'Поддержание'}.get(str(goal or '').lower(), fit(goal))


def normalize(data):
    clients = data.get('clients') or {}
    if isinstance(clients, list):
        clients = {str(c.get('id')): c for c in clients}
    return {
        'clients': clients,
        'measures': data.get('measures') if isinstance(data.get('measures'), list) else [],
        'workouts': data.get('workouts') if isinstance(data.get('workouts'), list) else [],
        'nutrition': data.get('nutrition') if isinstance(data.get('nutrition'), list) else [],
    }


def footer(draw, client_name, page_no, total):
    y = H - 46
    rect(draw, (0, y, W, H), HEADER, radius=0)
    txt(draw, (MARGIN, y + 24), f'FitTracker PRO  •  {client_name}  •  Отчет {datetime.now().strftime("%d.%m.%Y")}', size=18, fill=MUTED)
    txt(draw, (W - MARGIN, y + 24), f'Стр. {page_no}/{total}', size=18, fill=MUTED, anchor='ra')


def stat_card(draw, box, label, value, color):
    rect(draw, box, PANEL, outline=BORDER, width=2, radius=20)
    x1, y1, x2, y2 = box
    txt(draw, (x1 + 22, y1 + 24), label, size=18, fill=MUTED, bold=True)
    txt(draw, (x1 + 22, y1 + 78), value, size=42, fill=color, bold=True)
    draw.rectangle((x1, y2 - 6, x2, y2), fill=color)


def draw_header(draw, client, subtitle):
    rect(draw, (0, 0, W, 128), HEADER, radius=0)
    client_name = f"{fit(client.get('fname'))} {fit(client.get('lname'))}".strip()
    txt(draw, (MARGIN, 40), 'FITTRACKER PRO', size=58, fill=ACCENT, bold=True)
    txt(draw, (MARGIN, 86), subtitle, size=24, fill=MUTED)
    txt(draw, (W - MARGIN, 42), client_name, size=34, fill=TEXT, bold=True, anchor='ra')
    txt(draw, (W - MARGIN, 84), f"{goal_label(client.get('goal'))} • {fit(client.get('age'))} лет • {fit(client.get('height'))} см", size=22, fill=ORANGE, anchor='ra')


def summary_page(client, measures, workouts, nutrition):
    img, draw = page()
    draw_header(draw, client, 'Персональный отчет о прогрессе')
    client_name = f"{fit(client.get('fname'))} {fit(client.get('lname'))}".strip()
    first = measures[0] if measures else {}
    last = measures[-1] if measures else {}
    sw = num(client.get('sw'))
    gw = num(client.get('gw'))
    cw = num(last.get('weight'))
    if cw is None:
        cw = sw
    progress = 0
    if sw is not None and gw is not None and cw is not None and sw != gw:
        progress = max(0, min(100, round(abs(sw - cw) / abs(sw - gw) * 100)))

    card_y = 160
    card_w = 390
    gap = 24
    xs = [MARGIN + i * (card_w + gap) for i in range(4)]
    stat_card(draw, (xs[0], card_y, xs[0] + card_w, card_y + 130), 'ВЕС СЕЙЧАС', f'{fit(cw)} кг', ACCENT)
    stat_card(draw, (xs[1], card_y, xs[1] + card_w, card_y + 130), 'ПРОГРЕСС', f'{progress}%', TEAL)
    diff = (cw - num(first.get('weight'))) if num(first.get('weight')) is not None and cw is not None else None
    diff_label = f'{diff:+.1f} кг' if diff is not None else '—'
    stat_card(draw, (xs[2], card_y, xs[2] + card_w, card_y + 130), 'ИЗМЕНЕНИЕ ВЕСА', diff_label, SUCCESS if diff is not None and diff <= 0 else ORANGE)
    stat_card(draw, (xs[3], card_y, xs[3] + card_w, card_y + 130), 'ТРЕНИРОВОК', str(len(workouts)), PURPLE)

    rect(draw, (MARGIN, 330, W - MARGIN, 470), PANEL, outline=BORDER, width=2)
    txt(draw, (MARGIN + 28, 366), 'Ключевые показатели', size=30, fill=TEXT, bold=True)
    info = [
        f'Стартовый вес: {fit(client.get("sw"))} кг',
        f'Текущий вес: {fit(cw)} кг',
        f'Целевой вес: {fit(client.get("gw"))} кг',
        f'Талия: {fit(last.get("waist"))} см',
        f'Бедра: {fit(last.get("hips"))} см',
        f'Процент жира: {fit(last.get("fat"))}%',
        f'Замеров: {len(measures)}',
        f'Записей питания: {len(nutrition)}',
    ]
    col_x = [MARGIN + 30, MARGIN + 430]
    for idx, line in enumerate(info):
        x = col_x[idx // 4]
        y = 414 + (idx % 4) * 26
        txt(draw, (x, y), line, size=24, fill=TEXT)

    rect(draw, (MARGIN, 510, W - MARGIN, 760), PANEL, outline=BORDER, width=2)
    txt(draw, (MARGIN + 28, 548), 'Профиль клиента', size=30, fill=TEXT, bold=True)
    profile = [
        f'Имя: {client_name}',
        f'Возраст: {fit(client.get("age"))}   Пол: {fit(client.get("gender"))}   Рост: {fit(client.get("height"))} см',
        f'Телефон: {fit(client.get("phone"))}',
        f'Дата старта: {fit(client.get("startDate"))}',
        f'Цель: {goal_label(client.get("goal"))}',
        f'Заметки: {trunc(client.get("notes"), 90)}',
    ]
    for i, line in enumerate(profile):
        txt(draw, (MARGIN + 30, 594 + i * 28), line, size=24, fill=TEXT)

    rect(draw, (MARGIN, 800, W - MARGIN, 1120), PANEL, outline=BORDER, width=2)
    txt(draw, (MARGIN + 28, 838), 'Последние замеры', size=30, fill=TEXT, bold=True)
    headers = [('Дата', 150), ('Вес', 120), ('% жира', 140), ('Талия', 130), ('Бедра', 130), ('Δ вес', 120), ('Комментарий', 620)]
    x = MARGIN + 24
    for label, width in headers:
        txt(draw, (x, 882), label, size=18, fill=MUTED, bold=True)
        x += width
    y = 914
    recent = measures[-5:] if measures else []
    prev = None
    for row in recent:
        draw.rectangle((MARGIN + 18, y - 18, W - MARGIN - 18, y + 18), fill=PANEL_ALT)
        delta = '—'
        if prev and num(row.get('weight')) is not None and num(prev.get('weight')) is not None:
            delta = f'{num(row.get("weight")) - num(prev.get("weight")):+.1f}'
        cells = [fit(row.get('date')), fit(row.get('weight')), fit(row.get('fat')), fit(row.get('waist')), fit(row.get('hips')), delta, trunc(row.get('notes'), 28)]
        widths = [150, 120, 140, 130, 130, 120, 620]
        xx = MARGIN + 24
        for c, width in zip(cells, widths):
            txt(draw, (xx, y), c, size=22, fill=TEXT)
            xx += width
        prev = row
        y += 42

    footer(draw, client_name, 1, 3)
    return img


def table_page(client, title, headers, rows, page_no):
    img, draw = page()
    draw_header(draw, client, title)
    client_name = f"{fit(client.get('fname'))} {fit(client.get('lname'))}".strip()
    rect(draw, (MARGIN, 160, W - MARGIN, 1120), PANEL, outline=BORDER, width=2)
    txt(draw, (MARGIN + 28, 198), title, size=30, fill=TEXT, bold=True)
    x = MARGIN + 24
    for label, width in headers:
        txt(draw, (x, 242), label, size=18, fill=MUTED, bold=True)
        x += width
    y = 276
    for idx, row in enumerate(rows[:18]):
        draw.rectangle((MARGIN + 18, y - 18, W - MARGIN - 18, y + 18), fill=PANEL_ALT if idx % 2 == 0 else PANEL)
        xx = MARGIN + 24
        for value, width, color, bold in row:
            txt(draw, (xx, y), trunc(value, max(6, width // 18)), size=21, fill=color, bold=bold)
            xx += width
        y += 42
    footer(draw, client_name, page_no, 3)
    return img


def workouts_page(client, workouts):
    headers = [('Дата', 140), ('Тип', 140), ('Упражнение', 360), ('Подходы', 140), ('Вес', 120), ('Длит.', 120), ('Пульс', 100), ('Комментарий', 530)]
    rows = []
    for w in workouts:
        exercises = w.get('exercises') or []
        if not exercises:
            exercises = [{}]
        for idx, e in enumerate(exercises):
            rows.append([
                (fit(w.get('date')) if idx == 0 else '', 140, TEXT, False),
                (fit(w.get('type')) if idx == 0 else '', 140, PURPLE, False),
                (fit(e.get('name')), 360, ACCENT, True),
                (f"{fit(e.get('sets'))}x{fit(e.get('reps'))}", 140, TEXT, False),
                (fit(e.get('weight')), 120, TEAL, True),
                (fit(w.get('duration')) if idx == 0 else '', 120, TEXT, False),
                (fit(w.get('hr')) if idx == 0 else '', 100, BLUE, False),
                (trunc(w.get('notes') if idx == 0 else '', 26), 530, MUTED, False),
            ])
    return table_page(client, 'Тренировочный журнал', headers, rows, 2)


def nutrition_page(client, nutrition):
    headers = [('Дата', 140), ('Факт', 120), ('Норма', 120), ('Откл.', 120), ('Белки', 110), ('Жиры', 110), ('Углев.', 120), ('Вода', 110), ('Коррекция', 280), ('Причина', 280)]
    rows = []
    for n in nutrition:
        d = None
        if num(n.get('calFact')) is not None and num(n.get('calNorm')) is not None:
            d = num(n.get('calFact')) - num(n.get('calNorm'))
        rows.append([
            (fit(n.get('date')), 140, TEXT, False),
            (fit(n.get('calFact')), 120, ACCENT, True),
            (fit(n.get('calNorm')), 120, TEAL, False),
            (f'{d:+.0f}' if d is not None else '—', 120, SUCCESS if d is not None and d <= 0 else ORANGE, True),
            (fit(n.get('prot')), 110, TEAL, False),
            (fit(n.get('fat')), 110, ORANGE, False),
            (fit(n.get('carb')), 120, PINK, False),
            (fit(n.get('water')), 110, BLUE, False),
            (trunc(n.get('correction'), 18), 280, ACCENT, False),
            (trunc(n.get('reason'), 18), 280, MUTED, False),
        ])
    return table_page(client, 'Питание и прогресс', headers, rows, 3)


def main():
    if len(sys.argv) != 4:
        raise SystemExit('usage: export_fittracker_pdf.py <data.json> <client_id> <out.pdf>')
    data_path, client_id, out_path = sys.argv[1:4]
    data = normalize(json.loads(Path(data_path).read_text(encoding='utf-8')))
    client = data['clients'].get(str(client_id))
    if not client:
        raise SystemExit('client_not_found')
    measures = sorted([m for m in data['measures'] if str(m.get('clientId')) == str(client_id)], key=lambda x: str(x.get('date') or ''))
    workouts = sorted([w for w in data['workouts'] if str(w.get('clientId')) == str(client_id)], key=lambda x: str(x.get('date') or ''))
    nutrition = sorted([n for n in data['nutrition'] if str(n.get('clientId')) == str(client_id)], key=lambda x: str(x.get('date') or ''))
    pages = [summary_page(client, measures, workouts, nutrition), workouts_page(client, workouts), nutrition_page(client, nutrition)]
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    rgb = [p.convert('RGB') for p in pages]
    rgb[0].save(out_path, 'PDF', resolution=150.0, save_all=True, append_images=rgb[1:])

if __name__ == '__main__':
    main()
