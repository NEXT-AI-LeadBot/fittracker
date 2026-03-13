from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from datetime import date, timedelta

wb = Workbook()

# ---------- styles ----------
NAVY = '1F2A44'
BLUE = '2F80ED'
LIGHT = 'EEF4FF'
WHITE = 'FFFFFF'
BORDER = Border(
    left=Side(style='thin', color='D0D7DE'),
    right=Side(style='thin', color='D0D7DE'),
    top=Side(style='thin', color='D0D7DE'),
    bottom=Side(style='thin', color='D0D7DE')
)

def header(cell):
    cell.font = Font(bold=True, color=WHITE)
    cell.fill = PatternFill('solid', fgColor=NAVY)
    cell.alignment = Alignment(horizontal='center', vertical='center')
    cell.border = BORDER

def label(cell):
    cell.font = Font(bold=True, color=NAVY)
    cell.fill = PatternFill('solid', fgColor=LIGHT)
    cell.border = BORDER

def box(cell):
    cell.border = BORDER
    cell.alignment = Alignment(horizontal='center', vertical='center')

# ---------- sheets ----------
ws_clients = wb.active
ws_clients.title = 'Клиенты'
ws_meas = wb.create_sheet('Замеры')
ws_food = wb.create_sheet('Питание')
ws_work = wb.create_sheet('Тренировки')
ws_ex = wb.create_sheet('Упражнения')
ws_prog = wb.create_sheet('Прогресс')

# ---------- clients ----------
clients_headers = ['client_id','ФИО','Пол','Возраст','Рост_см','Старт_вес_кг','Цель','Тренер']
for c,h in enumerate(clients_headers,1):
    ws_clients.cell(1,c,h)
    header(ws_clients.cell(1,c))

client_rows = [
    ['CL-0001','Анна Петрова','Ж',32,168,74.8,'Похудение','Сергей'],
    ['CL-0002','Игорь Смирнов','М',29,181,92.2,'Рекомпозиция','Сергей'],
    ['CL-0003','Мария Иванова','Ж',41,164,81.0,'Похудение','Сергей'],
]
for r,row in enumerate(client_rows,2):
    for c,v in enumerate(row,1):
        ws_clients.cell(r,c,v)
        box(ws_clients.cell(r,c))

for col,w in {'A':12,'B':24,'C':8,'D':10,'E':10,'F':14,'G':18,'H':14}.items():
    ws_clients.column_dimensions[col].width = w

# ---------- measurements ----------
meas_headers = ['measure_id','client_id','Дата','Вес_кг','Грудь_см','Талия_см','Бёдра_см','Комментарий']
for c,h in enumerate(meas_headers,1):
    ws_meas.cell(1,c,h)
    header(ws_meas.cell(1,c))

base = date.today() - timedelta(days=28)
meas_rows = [
    ['M-001','CL-0001',base,74.8,92,78,101,'старт'],
    ['M-002','CL-0001',base+timedelta(days=7),74.0,91.6,77,100.3,'неделя 1'],
    ['M-003','CL-0001',base+timedelta(days=14),73.2,91.2,76.1,99.6,'неделя 2'],
    ['M-004','CL-0001',base+timedelta(days=21),72.6,90.9,75.3,99.0,'неделя 3'],
]
for r,row in enumerate(meas_rows,2):
    for c,v in enumerate(row,1):
        ws_meas.cell(r,c,v)
        box(ws_meas.cell(r,c))
    ws_meas.cell(r,3).number_format = 'DD.MM.YYYY'

for col,w in {'A':12,'B':12,'C':13,'D':10,'E':10,'F':10,'G':10,'H':20}.items():
    ws_meas.column_dimensions[col].width = w

# ---------- nutrition ----------
food_headers = ['food_id','client_id','Дата','Ккал','Белки','Жиры','Угли','Соблюдение_%','Корректировка']
for c,h in enumerate(food_headers,1):
    ws_food.cell(1,c,h)
    header(ws_food.cell(1,c))

food_rows = [
    ['N-001','CL-0001',base,1800,130,60,170,84,''],
    ['N-002','CL-0001',base+timedelta(days=1),1800,130,60,170,90,''],
    ['N-003','CL-0001',base+timedelta(days=2),1750,130,55,165,88,'снизили жиры'],
]
for r,row in enumerate(food_rows,2):
    for c,v in enumerate(row,1):
        ws_food.cell(r,c,v)
        box(ws_food.cell(r,c))
    ws_food.cell(r,3).number_format = 'DD.MM.YYYY'

for col,w in {'A':10,'B':12,'C':13,'D':10,'E':10,'F':10,'G':10,'H':14,'I':22}.items():
    ws_food.column_dimensions[col].width = w

# ---------- workouts ----------
work_headers = ['workout_id','client_id','Дата','Тип','Длит_мин','RPE','Комментарий']
for c,h in enumerate(work_headers,1):
    ws_work.cell(1,c,h)
    header(ws_work.cell(1,c))

work_rows = [
    ['W-001','CL-0001',base+timedelta(days=1),'Верх',55,7,''],
    ['W-002','CL-0001',base+timedelta(days=3),'Низ',60,8,''],
    ['W-003','CL-0001',base+timedelta(days=8),'FullBody',50,7,''],
    ['W-004','CL-0001',base+timedelta(days=11),'Низ',58,8,''],
]
for r,row in enumerate(work_rows,2):
    for c,v in enumerate(row,1):
        ws_work.cell(r,c,v)
        box(ws_work.cell(r,c))
    ws_work.cell(r,3).number_format = 'DD.MM.YYYY'

for col,w in {'A':12,'B':12,'C':13,'D':12,'E':10,'F':8,'G':22}.items():
    ws_work.column_dimensions[col].width = w

# ---------- exercises ----------
ex_headers = ['ex_id','client_id','Дата','Упражнение','Подходы','Повторы','Вес_кг','RPE']
for c,h in enumerate(ex_headers,1):
    ws_ex.cell(1,c,h)
    header(ws_ex.cell(1,c))

ex_rows = [
    ['E-001','CL-0001',base+timedelta(days=1),'Присед',4,'10/8/8/6',35,8],
    ['E-002','CL-0001',base+timedelta(days=11),'Присед',4,'10/8/8/6',45,8],
    ['E-003','CL-0001',base+timedelta(days=1),'Жим лёжа',4,'10/8/6/6',25,8],
    ['E-004','CL-0001',base+timedelta(days=11),'Жим лёжа',4,'10/8/8/6',33,8],
]
for r,row in enumerate(ex_rows,2):
    for c,v in enumerate(row,1):
        ws_ex.cell(r,c,v)
        box(ws_ex.cell(r,c))
    ws_ex.cell(r,3).number_format = 'DD.MM.YYYY'

for col,w in {'A':10,'B':12,'C':13,'D':20,'E':10,'F':12,'G':10,'H':8}.items():
    ws_ex.column_dimensions[col].width = w

# ---------- progress dashboard ----------
ws_prog.merge_cells('A1:H1')
ws_prog['A1'] = 'РАБОЧАЯ ТАБЛИЦА ПРОГРЕССА КЛИЕНТА'
ws_prog['A1'].font = Font(bold=True, color=WHITE, size=14)
ws_prog['A1'].fill = PatternFill('solid', fgColor=BLUE)
ws_prog['A1'].alignment = Alignment(horizontal='center')

ws_prog['A3'] = 'Клиент (client_id)'
ws_prog['C3'] = 'Период, дней (опция)'
ws_prog['E3'] = 'Дата от'
ws_prog['G3'] = 'Дата до'
for c in ['A3','C3','E3','G3']:
    label(ws_prog[c])

ws_prog['B3'] = 'CL-0001'
ws_prog['D3'] = 14
ws_prog['F3'] = base
ws_prog['H3'] = base + timedelta(days=21)
ws_prog['F3'].number_format = 'DD.MM.YYYY'
ws_prog['H3'].number_format = 'DD.MM.YYYY'
for c in ['B3','D3','F3','H3']:
    box(ws_prog[c])

ws_prog['A5'] = 'ВАЖНО: меняйте client_id и даты. Все показатели ниже пересчитываются автоматически.'
ws_prog.merge_cells('A5:H5')
ws_prog['A5'].font = Font(italic=True, color=NAVY)

# KPI labels
kpis = [
    ('A7','Вес начальный, кг'), ('A8','Вес текущий, кг'), ('A9','Δ Вес, кг'),
    ('C7','Талия начальная, см'), ('C8','Талия текущая, см'), ('C9','Δ Талия, см'),
    ('E7','Грудь начальная, см'), ('E8','Грудь текущая, см'), ('E9','Δ Грудь, см'),
    ('G7','Бёдра начальные, см'), ('G8','Бёдра текущие, см'), ('G9','Δ Бёдра, см'),
]
for cell,text in kpis:
    ws_prog[cell] = text
    label(ws_prog[cell])

# formulas by date range + client
ws_prog['B7'] = '=IFERROR(INDEX(Замеры!D:D,MATCH(1,(Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3),0)),"")'
ws_prog['B8'] = '=IFERROR(LOOKUP(2,1/((Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3)),Замеры!D:D),"")'
ws_prog['B9'] = '=IF(OR(B7="",B8=""),"",B8-B7)'

ws_prog['D7'] = '=IFERROR(INDEX(Замеры!F:F,MATCH(1,(Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3),0)),"")'
ws_prog['D8'] = '=IFERROR(LOOKUP(2,1/((Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3)),Замеры!F:F),"")'
ws_prog['D9'] = '=IF(OR(D7="",D8=""),"",D8-D7)'

ws_prog['F7'] = '=IFERROR(INDEX(Замеры!E:E,MATCH(1,(Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3),0)),"")'
ws_prog['F8'] = '=IFERROR(LOOKUP(2,1/((Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3)),Замеры!E:E),"")'
ws_prog['F9'] = '=IF(OR(F7="",F8=""),"",F8-F7)'

ws_prog['H7'] = '=IFERROR(INDEX(Замеры!G:G,MATCH(1,(Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3),0)),"")'
ws_prog['H8'] = '=IFERROR(LOOKUP(2,1/((Замеры!B:B=$B$3)*(Замеры!C:C>=$F$3)*(Замеры!C:C<=$H$3)),Замеры!G:G),"")'
ws_prog['H9'] = '=IF(OR(H7="",H8=""),"",H8-H7)'

for c in ['B7','B8','B9','D7','D8','D9','F7','F8','F9','H7','H8','H9']:
    box(ws_prog[c])

# Additional metrics
ws_prog['A11'] = 'Тренировок за период'
ws_prog['A12'] = 'Средний RPE за период'
ws_prog['A13'] = 'Среднее соблюдение питания, %'
ws_prog['A14'] = 'Кол-во записей питания'
for c in ['A11','A12','A13','A14']:
    label(ws_prog[c])

ws_prog['B11'] = '=COUNTIFS(Тренировки!B:B,$B$3,Тренировки!C:C,">="&$F$3,Тренировки!C:C,"<="&$H$3)'
ws_prog['B12'] = '=IFERROR(AVERAGEIFS(Тренировки!F:F,Тренировки!B:B,$B$3,Тренировки!C:C,">="&$F$3,Тренировки!C:C,"<="&$H$3),"")'
ws_prog['B13'] = '=IFERROR(AVERAGEIFS(Питание!H:H,Питание!B:B,$B$3,Питание!C:C,">="&$F$3,Питание!C:C,"<="&$H$3),"")'
ws_prog['B14'] = '=COUNTIFS(Питание!B:B,$B$3,Питание!C:C,">="&$F$3,Питание!C:C,"<="&$H$3)'
for c in ['B11','B12','B13','B14']:
    box(ws_prog[c])

# Exercise progress block
ws_prog['D11'] = 'Упражнение'
ws_prog['D12'] = 'Вес старт, кг'
ws_prog['D13'] = 'Вес текущий, кг'
ws_prog['D14'] = 'Δ Вес упражнения, кг'
for c in ['D11','D12','D13','D14']:
    label(ws_prog[c])

ws_prog['E11'] = 'Присед'
ws_prog['E12'] = '=IFERROR(INDEX(Упражнения!G:G,MATCH(1,(Упражнения!B:B=$B$3)*(Упражнения!D:D=$E$11)*(Упражнения!C:C>=$F$3)*(Упражнения!C:C<=$H$3),0)),"")'
ws_prog['E13'] = '=IFERROR(LOOKUP(2,1/((Упражнения!B:B=$B$3)*(Упражнения!D:D=$E$11)*(Упражнения!C:C>=$F$3)*(Упражнения!C:C<=$H$3)),Упражнения!G:G),"")'
ws_prog['E14'] = '=IF(OR(E12="",E13=""),"",E13-E12)'
for c in ['E11','E12','E13','E14']:
    box(ws_prog[c])

# simple data validation
dv_client = DataValidation(type='list', formula1='Клиенты!$A$2:$A$200', allow_blank=False)
ws_prog.add_data_validation(dv_client)
dv_client.add(ws_prog['B3'])

dv_ex = DataValidation(type='list', formula1='Упражнения!$D$2:$D$200', allow_blank=False)
ws_prog.add_data_validation(dv_ex)
dv_ex.add(ws_prog['E11'])

# widths
for col,w in {'A':32,'B':18,'C':22,'D':24,'E':18,'F':18,'G':22,'H':18}.items():
    ws_prog.column_dimensions[col].width = w

# freeze
for s in [ws_clients, ws_meas, ws_food, ws_work, ws_ex, ws_prog]:
    s.freeze_panes = 'A2'

out = '/root/.openclaw/workspace/projects/автоматизация-для-сергея/TRAINER_TABLE_WORKING_V1.xlsx'
wb.save(out)
print(out)
