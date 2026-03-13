from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
import json, sys
from pathlib import Path

if len(sys.argv) not in (4, 5):
    print('usage: template data out [client_id]')
    raise SystemExit(1)

template_path = Path(sys.argv[1])
data_path = Path(sys.argv[2])
out_path = Path(sys.argv[3])
client_filter = str(sys.argv[4]) if len(sys.argv) == 5 else None

with open(data_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

clients = list((data.get('clients') or {}).values()) if isinstance(data.get('clients'), dict) else list(data.get('clients') or [])
if client_filter is not None:
    clients = [c for c in clients if str(c.get('id')) == client_filter]
logs = data.get('logs') or []
workouts = data.get('workouts') or []
measurements = data.get('measurements') or data.get('measures') or []
nutrition = data.get('nutrition') or []

wb = load_workbook(template_path)
main = wb[wb.sheetnames[0]]
base_client_sheets = wb.sheetnames[1:] or []
while len(base_client_sheets) < max(1, len(clients)):
    src = wb[base_client_sheets[-1]]
    cp = wb.copy_worksheet(src)
    base_client_sheets.append(cp.title)

def goal_label(goal):
    return '📉 Похудение' if goal == 'loss' else ('📈 Набор массы' if goal == 'gain' else '⚖️ Поддержание')

def calc_progress(start, goal, current):
    try:
        start=float(start); goal=float(goal); current=float(current)
    except Exception:
        return '—'
    total=abs(start-goal)
    if total == 0:
        return '0.0%'
    done=abs(start-current)
    pct=max(0,min(100,done/total*100))
    return f'{pct:.1f}%'

def clear_range(ws, start_row, end_row, start_col, end_col):
    for r in ws.iter_rows(min_row=start_row, max_row=end_row, min_col=start_col, max_col=end_col):
        for c in r:
            if isinstance(c, MergedCell):
                continue
            c.value = None


def next_writable_row(ws, row, start_col, end_col):
    while True:
        blocked = False
        for col in range(start_col, end_col + 1):
            if isinstance(ws.cell(row, col), MergedCell):
                blocked = True
                break
        if not blocked:
            return row
        row += 1


def ensure_sheet(idx, client):
    ws = wb[wb.sheetnames[idx+1]]
    title = f"👤 {client.get('fname','')} {client.get('lname','')}".strip()
    ws.title = title[:31] if title else f'Клиент {idx+1}'
    return ws

def get_client_measurements(cid):
    return sorted([m for m in measurements if str(m.get('clientId')) == str(cid)], key=lambda x: str(x.get('date','')))

def get_client_workouts(cid):
    rows=[]
    for w in logs:
        if str(w.get('clientId')) == str(cid):
            rows.append({
                'date': w.get('date','—'), 'exercise': w.get('exercise','—'), 'muscle': w.get('muscle','—'),
                'sets': w.get('sets','—'), 'reps': w.get('reps','—'), 'weight': w.get('weight','—'),
                'prevWeight': w.get('prevWeight','—'), 'delta': (float(w['weight'])-float(w['prevWeight'])) if w.get('prevWeight') not in (None,'', '—') and w.get('weight') not in (None,'','—') else '—',
                'duration': w.get('duration','—'), 'hr': w.get('pulse') or w.get('hr') or '—', 'type': w.get('type','—'), 'feel': w.get('feel','—'), 'notes': w.get('comment') or w.get('notes') or '—'
            })
    for w in workouts:
        if str(w.get('clientId')) == str(cid):
            exs = w.get('exercises') or [{}]
            for e in exs:
                rows.append({
                    'date': w.get('date','—'), 'exercise': e.get('name') or w.get('exercise','—'), 'muscle': e.get('muscle','—'),
                    'sets': e.get('sets') or w.get('sets','—'), 'reps': e.get('reps') or w.get('reps','—'), 'weight': e.get('weight') or w.get('weight','—'),
                    'prevWeight': e.get('prevWeight') or w.get('prevWeight','—'),
                    'delta': (float(e['weight'])-float(e['prevWeight'])) if e.get('prevWeight') not in (None,'', '—') and e.get('weight') not in (None,'','—') else '—',
                    'duration': w.get('duration','—'), 'hr': w.get('hr') or w.get('pulse') or '—', 'type': w.get('type','—'), 'feel': w.get('feel','—'), 'notes': e.get('note') or w.get('notes') or '—'
                })
    return sorted(rows, key=lambda x: str(x.get('date','')))

def get_client_nutrition(cid):
    return sorted([n for n in nutrition if str(n.get('clientId')) == str(cid)], key=lambda x: str(x.get('date','')))

clear_range(main, 6, 50, 2, 8)
row = 6
for c in clients:
    row = next_writable_row(main, row, 2, 8)
    cms = get_client_measurements(c.get('id'))
    current = cms[-1].get('weight') if cms else (c.get('sw') or '—')
    visits = len(get_client_workouts(c.get('id')))
    main[f'B{row}'] = f"👤 {c.get('fname','')} {c.get('lname','')}".strip()
    main[f'C{row}'] = goal_label(c.get('goal'))
    main[f'D{row}'] = c.get('sw') or '—'
    main[f'E{row}'] = c.get('gw') or '—'
    main[f'F{row}'] = current or '—'
    main[f'G{row}'] = calc_progress(c.get('sw'), c.get('gw'), current)
    main[f'H{row}'] = visits
    row += 1

for idx, c in enumerate(clients):
    ws = ensure_sheet(idx, c)
    ms = get_client_measurements(c.get('id'))
    ws['B1'] = f"👤  {(c.get('fname') or '').upper()} {(c.get('lname') or '').upper()}".strip()
    ws['N1'] = f"🎯 {goal_label(c.get('goal'))}   Старт: {c.get('sw') or '—'} кг   Цель: {c.get('gw') or '—'} кг"
    note = c.get('notes') or 'Нет ограничений'
    ws['B2'] = f"Возраст: {c.get('age') or '—'} лет  |  Пол: {c.get('gender') or '—'}  |  Рост: {c.get('height') or '—'} см  |  {note}"

    clear_range(ws, 6, 20, 2, 17)
    prev = None
    r = 6
    for m in ms:
        r = next_writable_row(ws, r, 2, 17)
        dw = round(float(m.get('weight',0)) - float(prev.get('weight',0)), 1) if prev and m.get('weight') not in (None,'') and prev.get('weight') not in (None,'') else '—'
        dwa = round(float(m.get('waist',0)) - float(prev.get('waist',0)), 1) if prev and m.get('waist') not in (None,'') and prev.get('waist') not in (None,'') else '—'
        dh = round(float(m.get('hips',0)) - float(prev.get('hips',0)), 1) if prev and m.get('hips') not in (None,'') and prev.get('hips') not in (None,'') else '—'
        vals = [m.get('date','—'), m.get('weight','—'), m.get('fat','—'), m.get('chest','—'), m.get('waist','—'), m.get('hips','—'), m.get('armR') or m.get('biceps') or '—', m.get('armL','—'), m.get('thighR','—'), m.get('thighL','—'), m.get('calf','—'), dw, dwa, dh, calc_progress(c.get('sw'), c.get('gw'), m.get('weight')), '🏁 Старт' if prev is None else ('✅ Снизился' if c.get('goal') != 'gain' and str(dw).startswith('-') else ('⬆️ Вырос' if c.get('goal')=='gain' and str(dw) not in ('—','0','0.0') else '➖ Без изменений'))]
        for i,v in enumerate(vals, start=2):
            ws.cell(r,i).value = v
        prev = m
        r += 1

    clear_range(ws, 23, 56, 2, 14)
    r = 23
    for w in get_client_workouts(c.get('id')):
        r = next_writable_row(ws, r, 2, 14)
        vals = [w['date'], w['exercise'], w['muscle'], w['sets'], w['reps'], w['weight'], w['prevWeight'], w['delta'], w['duration'], w['hr'], w['type'], w['feel'], w['notes']]
        for i,v in enumerate(vals, start=2):
            ws.cell(r,i).value = v
        r += 1

    current_weight = (ms[-1].get('weight') if ms else (c.get('sw') or '—'))
    clear_range(ws, 59, 100, 2, 14)
    ws['B58'] = 'Текущий вес →'; ws['B59'] = current_weight
    ws['D58'] = 'TDEE'; ws['F58'] = 'Норма ккал'; ws['H58'] = 'Белки (г)'; ws['J58'] = 'Жиры (г)'; ws['L58'] = 'Углеводы (г)'
    r = 62
    for n in get_client_nutrition(c.get('id')):
        r = next_writable_row(ws, r, 2, 14)
        vals = [n.get('date','—'), n.get('calFact') or n.get('kcal') or '—', n.get('calNorm','—'), (float((n.get('calFact') or n.get('kcal') or 0)) - float(n.get('calNorm') or 0)) if n.get('calNorm') not in (None,'') and (n.get('calFact') or n.get('kcal')) not in (None,'') else '—', n.get('prot') or n.get('protein') or '—', '—', n.get('fat','—'), '—', n.get('carb','—'), '—', n.get('water','—'), n.get('correction','—'), n.get('reason','—')]
        for i,v in enumerate(vals, start=2):
            ws.cell(r,i).value = v
        r += 1

while len(wb.sheetnames) > len(clients) + 1:
    wb.remove(wb[wb.sheetnames[-1]])

out_path.parent.mkdir(parents=True, exist_ok=True)
wb.save(out_path)
print(out_path)

