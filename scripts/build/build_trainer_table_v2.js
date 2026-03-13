import XLSX from 'xlsx';

const wb = XLSX.utils.book_new();

function addSheet(name, headers, sampleRows=[]) {
  const ws = XLSX.utils.aoa_to_sheet([headers, ...sampleRows]);
  ws['!freeze'] = { xSplit: 0, ySplit: 1 };
  ws['!autofilter'] = { ref: `A1:${String.fromCharCode(64+headers.length)}1` };
  ws['!cols'] = headers.map(h => ({ wch: Math.max(14, Math.min(28, h.length + 2)) }));
  XLSX.utils.book_append_sheet(wb, ws, name);
  return ws;
}

addSheet('clients', [
  'client_id','fio','phone','start_date','goal_type','plan_trainings_per_week','nutrition_protocol','status','trainer_name'
], [
  ['CL-0001','Пример Клиента','+7...','2026-03-01','похудение',3,'Базовый 1800ккал','active','Сергей']
]);

addSheet('measurements', [
  'measure_id','client_id','measure_date','weight_kg','chest_cm','waist_cm','hips_cm','notes'
], [
  ['M-0001','CL-0001','2026-03-01',78.5,94,78,102,'старт'],
  ['M-0002','CL-0001','2026-03-08',77.6,93,76.5,101,'неделя 1']
]);

addSheet('workouts', [
  'workout_id','client_id','workout_date','workout_type','duration_min','session_rpe','comment'
], [
  ['W-0001','CL-0001','2026-03-02','верх',55,7,'хорошо'],
  ['W-0002','CL-0001','2026-03-04','низ',60,8,'прогресс']
]);

addSheet('exercises_log', [
  'exercise_log_id','workout_id','client_id','exercise_name','set_count','rep_scheme','work_weight_kg','exercise_rpe','comment'
], [
  ['E-0001','W-0001','CL-0001','Жим лёжа',4,'10/8/8/6',40,8,''],
  ['E-0002','W-0002','CL-0001','Присед',4,'12/10/8/8',50,8,'']
]);

addSheet('nutrition_log', [
  'nutrition_id','client_id','entry_date','kcal_target','protein_g','fat_g','carbs_g','compliance_percent','adjustment_flag','adjustment_text'
], [
  ['N-0001','CL-0001','2026-03-02',1800,130,60,170,92,'no',''],
  ['N-0002','CL-0001','2026-03-03',1800,130,60,170,85,'yes','уменьшить быстрые углеводы вечером']
]);

// Dashboard with calculator controls + formulas placeholders
const dashboardRows = [
  ['ПАНЕЛЬ ТРЕНЕРА V2','','','','','',''],
  ['client_id','CL-0001','','ПРЕСЕТ (дней)','14','',''],
  ['date_from','','','date_to','','',''],
  ['Кнопка: РАССЧИТАТЬ ПРОГРЕСС (для приложения/скрипта)','', '', '', '', '', ''],
  ['','','','','','',''],
  ['KPI','Значение','','','','',''],
  ['Δ Вес (кг)','=IFERROR(LOOKUP(2,1/(measurements!B:B=B2),measurements!D:D)-INDEX(FILTER(measurements!D:D,measurements!B:B=B2),1),"")','','','','',''],
  ['Δ Талия (см)','=IFERROR(LOOKUP(2,1/(measurements!B:B=B2),measurements!F:F)-INDEX(FILTER(measurements!F:F,measurements!B:B=B2),1),"")','','','','',''],
  ['Тренировок за период','=COUNTIFS(workouts!B:B,B2)','','','','',''],
  ['Средний % питания','=IFERROR(AVERAGEIFS(nutrition_log!H:H,nutrition_log!B:B,B2),"")','','','','',''],
  ['Средний RPE','=IFERROR(AVERAGEIFS(workouts!F:F,workouts!B:B,B2),"")','','','','',''],
  ['','','','','','',''],
  ['ТОП УПРАЖНЕНИЯ','Последний вес','','','','',''],
  ['Жим лёжа','=IFERROR(LOOKUP(2,1/((exercises_log!C:C=B2)*(exercises_log!D:D=A14)),exercises_log!G:G),"")','','','','',''],
  ['Присед','=IFERROR(LOOKUP(2,1/((exercises_log!C:C=B2)*(exercises_log!D:D=A15)),exercises_log!G:G),"")','','','','','']
];

const wsDash = XLSX.utils.aoa_to_sheet(dashboardRows);
wsDash['!cols'] = [{wch:40},{wch:28},{wch:4},{wch:18},{wch:16},{wch:12},{wch:12}];
XLSX.utils.book_append_sheet(wb, wsDash, 'dashboard');

const out = 'TRAINER_TABLE_V2_TEMPLATE.xlsx';
XLSX.writeFile(wb, out);
console.log(out);
