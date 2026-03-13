from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, Reference, BarChart
from openpyxl.worksheet.datavalidation import DataValidation
from datetime import date, timedelta

wb = Workbook()
ws = wb.active
ws.title = 'dashboard'

# Colors
navy = '1F2A44'
blue = '2F80ED'
green = '27AE60'
yellow = 'F2C94C'
red = 'EB5757'
light = 'F7FAFC'
white = 'FFFFFF'

thin = Side(style='thin', color='D0D7DE')
box = Border(left=thin, right=thin, top=thin, bottom=thin)

# Header
ws.merge_cells('A1:J1')
ws['A1'] = 'TRAINER PROGRESS DASHBOARD — DEMO'
ws['A1'].font = Font(color=white, bold=True, size=16)
ws['A1'].fill = PatternFill('solid', fgColor=navy)
ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
ws.row_dimensions[1].height = 30

# Controls
ws['A3'] = 'Клиент'
ws['C3'] = 'Период (дней)'
ws['E3'] = 'Дата от'
ws['G3'] = 'Дата до'
for c in ['A3','C3','E3','G3']:
    ws[c].font = Font(bold=True)

ws['B3'] = 'Анна Петрова'
ws['D3'] = 14
ws['F3'] = date.today()-timedelta(days=14)
ws['H3'] = date.today()

# KPI cards
cards = [
    ('A5:B6','Δ Вес, кг','-2.4',blue),
    ('C5:D6','Δ Талия, см','-3.1',green),
    ('E5:F6','Тренировки','8 / 9',yellow),
    ('G5:H6','Питание, %','88%',blue),
    ('I5:J6','Статус','ХОРОШИЙ ПРОГРЕСС',green),
]
for rng,title,val,color in cards:
    ws.merge_cells(rng)
    cell = ws[rng.split(':')[0]]
    cell.value = f'{title}\n{val}'
    cell.fill = PatternFill('solid', fgColor=color)
    cell.font = Font(color=white, bold=True, size=12)
    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    for row in ws[rng]:
        for c in row:
            c.border = box

# Measurements table
ws['A8'] = 'ДИНАМИКА ЗАМЕРОВ'
ws['A8'].font = Font(bold=True, color=navy, size=12)
headers = ['Дата','Вес','Грудь','Талия','Бёдра','Питание %','Тренировок/нед']
for i,h in enumerate(headers,1):
    c = ws.cell(row=9,column=i,value=h)
    c.font = Font(bold=True,color=white)
    c.fill = PatternFill('solid', fgColor=navy)
    c.alignment = Alignment(horizontal='center')
    c.border = box

start = date.today()-timedelta(days=56)
weights=[74.8,74.5,74.1,73.9,73.5,73.2,72.9,72.4]
waist=[78,77.8,77.2,76.8,76.3,75.9,75.4,74.9]
chest=[92,92,91.8,91.7,91.5,91.4,91.2,91.0]
hips=[101,100.8,100.5,100.2,99.8,99.4,99.1,98.9]
nut=[82,84,85,86,87,88,89,90]
wcnt=[2,3,3,2,3,3,3,3]
for r in range(8):
    vals=[start+timedelta(days=7*r),weights[r],chest[r],waist[r],hips[r],nut[r],wcnt[r]]
    for c,v in enumerate(vals,1):
        cell=ws.cell(row=10+r,column=c,value=v)
        cell.border=box
        if c==1:
            cell.number_format='DD.MM.YY'
        cell.alignment=Alignment(horizontal='center')

# Exercise progression table
ws['A20']='ПРОГРЕСС ПО УПРАЖНЕНИЯМ'
ws['A20'].font = Font(bold=True, color=navy, size=12)
ex_headers=['Упражнение','Старт вес','Текущий вес','Δ','Повторы','RPE']
for i,h in enumerate(ex_headers,1):
    c=ws.cell(row=21,column=i,value=h)
    c.font=Font(bold=True,color=white)
    c.fill=PatternFill('solid', fgColor=navy)
    c.border=box
    c.alignment=Alignment(horizontal='center')
ex_rows=[
    ['Присед',35,50,15,'10/8/8',8],
    ['Жим лёжа',25,35,10,'10/8/6',8],
    ['Тяга верхнего блока',30,42,12,'12/10/8',7],
    ['Румынская тяга',30,45,15,'12/10/8',8],
]
for ri,row in enumerate(ex_rows,22):
    for ci,v in enumerate(row,1):
        c=ws.cell(row=ri,column=ci,value=v)
        c.border=box
        c.alignment=Alignment(horizontal='center')

# Charts
lc = LineChart()
lc.title = 'Вес и талия (8 недель)'
lc.y_axis.title = 'кг / см'
lc.style = 10
data = Reference(ws, min_col=2, max_col=4, min_row=9, max_row=17)
cats = Reference(ws, min_col=1, min_row=10, max_row=17)
lc.add_data(data, titles_from_data=True)
lc.set_categories(cats)
lc.height=7
lc.width=11
ws.add_chart(lc, 'H9')

bc = BarChart()
bc.title='Питание и тренировки'
bc.y_axis.title='% / кол-во'
bc.style=11
data2 = Reference(ws, min_col=6, max_col=7, min_row=9, max_row=17)
bc.add_data(data2, titles_from_data=True)
bc.set_categories(cats)
bc.height=7
bc.width=11
ws.add_chart(bc, 'H20')

# Widths
widths = {'A':18,'B':15,'C':15,'D':15,'E':15,'F':15,'G':15,'H':15,'I':15,'J':15}
for col,w in widths.items():
    ws.column_dimensions[col].width=w

# data sheets
for name, headers in [
    ('clients',['client_id','fio','goal','start_date','trainer']),
    ('measurements',['client_id','date','weight_kg','chest_cm','waist_cm','hips_cm']),
    ('workouts',['workout_id','client_id','date','type','duration_min','rpe']),
    ('exercises_log',['workout_id','client_id','exercise','sets','reps','weight_kg','rpe']),
    ('nutrition_log',['client_id','date','kcal','protein','fat','carbs','compliance_percent','correction'])
]:
    s=wb.create_sheet(name)
    for i,h in enumerate(headers,1):
        c=s.cell(row=1,column=i,value=h)
        c.font=Font(bold=True,color=white)
        c.fill=PatternFill('solid', fgColor=navy)
        s.column_dimensions[chr(64+i)].width=max(14,len(h)+3)

out='/root/.openclaw/workspace/projects/автоматизация-для-сергея/TRAINER_TABLE_PREMIUM_DEMO.xlsx'
wb.save(out)
print(out)
