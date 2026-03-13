import fs from 'fs';
import path from 'path';
import express from 'express';
import TelegramBot from 'node-telegram-bot-api';
import dotenv from 'dotenv';
import { execFile } from 'child_process';
import { promisify } from 'util';

dotenv.config({ path: path.resolve(process.cwd(), '.env') });

const TOKEN = process.env.TELEGRAM_BOT_TOKEN;
if (!TOKEN) throw new Error('TELEGRAM_BOT_TOKEN not set');

const DB_PATH = path.resolve(process.cwd(), 'backend', 'data.json');
const CHAT_CONTEXT_PATH = path.resolve(process.cwd(), 'backend', 'chat-context.json');
const app = express();
app.use(express.json());
const execFileAsync = promisify(execFile);
const STT_PY = path.resolve(process.cwd(), '.venv-stt', 'bin', 'python');
const STT_SCRIPT = path.resolve(process.cwd(), 'src', 'transcribe_voice.py');
const TMP_DIR = path.resolve(process.cwd(), 'tmp-voice');
const EXPORT_TMP_DIR = path.resolve(process.cwd(), 'tmp-export');
const PDF_SCRIPT = path.resolve(process.cwd(), 'backend', 'export_fittracker_pdf.py');
const EXCEL_SCRIPT = path.resolve(process.cwd(), 'backend', 'export_fittracker_template.py');
const EXCEL_TEMPLATE = path.resolve(process.cwd(), 'templates', 'fittracker_pro_final.xlsx');
if (!fs.existsSync(TMP_DIR)) fs.mkdirSync(TMP_DIR, { recursive: true });
if (!fs.existsSync(EXPORT_TMP_DIR)) fs.mkdirSync(EXPORT_TMP_DIR, { recursive: true });

if (!fs.existsSync(DB_PATH)) {
  fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });
  fs.writeFileSync(DB_PATH, JSON.stringify({ clients: {}, logs: [], measurements: [], nutrition: [], notes: [] }, null, 2));
}

if (!fs.existsSync(CHAT_CONTEXT_PATH)) {
  fs.writeFileSync(CHAT_CONTEXT_PATH, JSON.stringify({ chats: {} }, null, 2));
}

const readDb = () => JSON.parse(fs.readFileSync(DB_PATH, 'utf8'));
const writeDb = (db) => fs.writeFileSync(DB_PATH, JSON.stringify(db, null, 2));
const readChatContext = () => JSON.parse(fs.readFileSync(CHAT_CONTEXT_PATH, 'utf8'));
const writeChatContext = (ctx) => fs.writeFileSync(CHAT_CONTEXT_PATH, JSON.stringify(ctx, null, 2));
const normalize = (s = '') => s.trim().replace(/\s+/g, ' ').toLowerCase();
const today = () => new Date().toISOString().slice(0, 10);
const uid = () => String(Date.now());

const WEBHOOK_URL = process.env.WEBHOOK_URL || `https://raaipro.com/bot${TOKEN}`;
const bot = new TelegramBot(TOKEN);

function extractFio(text = '') {
  const m = text.match(/([А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+)/);
  return m ? m[1].trim() : null;
}

function splitFio(fio = '') {
  const parts = fio.trim().split(/\s+/);
  return { fname: parts[0] || '', lname: parts[1] || '' };
}

const FIO_STOPWORDS = new Set(['вес', 'рост', 'возраст', 'жир', 'талия', 'клиент', 'калории', 'питание', 'тренировка', 'подход', 'повтор', 'повторы', 'повторов', 'кг']);

function isValidFioCandidate(fio = '') {
  const parts = fio.trim().split(/\s+/).filter(Boolean);
  if (parts.length !== 2) return false;
  return parts.every((part) => {
    const clean = part.replace(/[^А-Яа-яЁё-]/g, '');
    if (clean.length < 2) return false;
    if (!/^[А-ЯЁ][а-яё-]+$/.test(clean)) return false;
    return !FIO_STOPWORDS.has(clean.toLowerCase());
  });
}

function findClientEntry(db, fio) {
  const target = normalize(fio);
  return Object.entries(db.clients || {}).find(([, c]) => normalize(`${c.fname || ''} ${c.lname || ''}`) === target || normalize(c.fio || '') === target);
}

function ensureClient(db, fio) {
  db.clients = db.clients || {};
  const found = findClientEntry(db, fio);
  if (found) return found;
  const id = uid();
  const { fname, lname } = splitFio(fio);
  db.clients[id] = {
    id,
    fname,
    lname,
    age: '',
    gender: 'Ж',
    height: '',
    sw: 0,
    gw: 0,
    goal: 'loss',
    activity: '1.55',
    phone: '',
    startDate: '',
    notes: ''
  };
  return [id, db.clients[id]];
}

function getChatClientId(chatId) {
  if (!chatId) return null;
  const ctx = readChatContext();
  return ctx.chats?.[String(chatId)]?.clientId || null;
}

function setChatClientId(chatId, clientId) {
  if (!chatId || !clientId) return;
  const ctx = readChatContext();
  ctx.chats = ctx.chats || {};
  ctx.chats[String(chatId)] = { clientId: String(clientId), ts: new Date().toISOString() };
  writeChatContext(ctx);
}

function getClientById(db, clientId) {
  const client = db.clients?.[String(clientId)];
  return client ? [String(clientId), client] : null;
}

function extractTraining(text = '') {
  const ex = (text.match(/(жим|присед|тяга|выпады|плечи|бицепс|трицепс|спина)/i) || [])[1] || null;
  const weight = Number((text.match(/(\d{1,3}(?:[\.,]\d)?)\s*кг/i) || [])[1]?.replace(',', '.')) || null;
  const reps = Number((text.match(/(\d{1,2})\s*(?:повт|повтор)/i) || [])[1]) || null;
  const sets = Number((text.match(/(\d{1,2})\s*(?:подход)/i) || [])[1]) || null;
  return ex && (weight || reps || sets) ? { ex, weight, reps, sets } : null;
}

function extractMeasurement(text = '') {
  const weight = Number((text.match(/вес\s*(\d{1,3}(?:[\.,]\d+)?)/i) || [])[1]?.replace(',', '.')) || null;
  const fat = Number((text.match(/жир\s*(\d{1,2}(?:[\.,]\d+)?)/i) || [])[1]?.replace(',', '.')) || null;
  const waist = Number((text.match(/талия\s*(\d{2,3}(?:[\.,]\d+)?)/i) || [])[1]?.replace(',', '.')) || null;
  return (weight || fat || waist) ? { weight, fat, waist } : null;
}

function extractNutrition(text = '') {
  const calFact = Number((text.match(/(?:ккал|калор(?:ии|аж)?)\s*(\d{3,4})/i) || [])[1]) || null;
  const prot = Number((text.match(/белк\w*\s*(\d{2,3})/i) || [])[1]) || null;
  const fat = Number((text.match(/жир\w*\s*(\d{1,3})/i) || [])[1]) || null;
  const carb = Number((text.match(/угл\w*\s*(\d{2,3})/i) || [])[1]) || null;
  return (calFact || prot || fat || carb) ? { calFact, prot, fat, carb } : null;
}

function calcKcal(text = '') {
  const nums = text.match(/\d+/g)?.map(Number) || [];
  if (nums.length < 3) return null;
  const [weight, height, age] = nums;
  const goal = /суш/i.test(text) ? 'сушка' : /набор/i.test(text) ? 'набор' : 'поддержание';
  const bmr = 10 * weight + 6.25 * height - 5 * age + 5;
  const base = Math.round(bmr * 1.4);
  const kcal = goal === 'сушка' ? Math.round(base * 0.85) : goal === 'набор' ? Math.round(base * 1.1) : base;
  return { kcal, goal };
}

function suggestNextWeight(last) {
  if (!last?.weight || !last?.reps) return 'Недостаточно данных для рекомендации.';
  if (Number(last.reps) < 12) return 'Вес пока не повышаем: не достигнуты 12 повторов.';
  return `Можно повысить вес: ${Number(last.weight) + 2.5} кг.`;
}

function clientCard(db, clientId, client) {
  const logs = (db.logs || []).filter(x => String(x.clientId) === String(clientId)).slice(-3);
  const exRows = logs.map(e => `• ${e.exercise}: ${e.weight || '—'}кг ${e.reps || '—'}×${e.sets || '—'}`).join('\n') || '• логов пока нет';
  const one = logs[logs.length - 1];
  return [
    `Клиент: ${client.fname || ''} ${client.lname || ''}`.trim(),
    `Ограничения: ${client.notes || 'не указаны'}`,
    `Последние тренировки:\n${exRows}`,
    `Рекомендация: ${suggestNextWeight(one)}`
  ].join('\n');
}

function makeReportBaseName(client, ext) {
  const raw = `FitTracker_${client.fname || 'client'}_${client.lname || ''}_${today()}.${ext}`.replace(/\s+/g, '_');
  return raw.replace(/[^A-Za-z0-9._-]/g, '_');
}

async function sendClientReport(chatId, kind, fio) {
  const db = readDb();
  const found = findClientEntry(db, fio);
  if (!found) {
    await bot.sendMessage(chatId, `Клиент "${fio}" не найден. Напишите точное имя и фамилию как в карточке.`);
    return;
  }

  const [clientId, client] = found;
  const ext = kind === 'pdf' ? 'pdf' : 'xlsx';
  const filename = makeReportBaseName(client, ext);
  const outPath = path.join(EXPORT_TMP_DIR, `${Date.now()}-${filename}`);

  try {
    if (kind === 'pdf') {
      await execFileAsync('python3', [PDF_SCRIPT, DB_PATH, String(clientId), outPath], { maxBuffer: 20 * 1024 * 1024 });
    } else {
      await execFileAsync('python3', [EXCEL_SCRIPT, EXCEL_TEMPLATE, DB_PATH, outPath, String(clientId)], { maxBuffer: 20 * 1024 * 1024 });
    }

    await bot.sendDocument(
      chatId,
      outPath,
      { caption: `${kind === 'pdf' ? 'PDF' : 'Excel'} готов: ${client.fname || ''} ${client.lname || ''}`.trim() },
      {
        filename,
        contentType: kind === 'pdf'
          ? 'application/pdf'
          : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
      }
    );
  } catch (e) {
    console.error(`Report error (${kind}):`, e);
    await bot.sendMessage(chatId, `Не удалось сформировать ${kind === 'pdf' ? 'PDF' : 'Excel'}. Попробуйте еще раз.`);
  } finally {
    try { fs.unlinkSync(outPath); } catch {}
  }
}

function upsertClientByText(text, chatId = null) {
  const db = readDb();
  db.logs = db.logs || [];
  db.measurements = db.measurements || [];
  db.nutrition = db.nutrition || [];
  db.notes = db.notes || [];

  const fio = extractFio(text);
  const validFio = fio && isValidFioCandidate(fio) ? fio : null;
  const t = extractTraining(text);
  const m = extractMeasurement(text);
  const n = extractNutrition(text);
  const hasActionableData = Boolean(t || m || n);

  let resolved = null;
  if (validFio) {
    resolved = ensureClient(db, validFio);
  } else if (chatId && hasActionableData) {
    const lastClientId = getChatClientId(chatId);
    if (lastClientId) resolved = getClientById(db, lastClientId);
  }

  if (!resolved) return null;

  const [clientId, client] = resolved;
  if (chatId) setChatClientId(chatId, clientId);

  if (/колен/i.test(text) && !String(client.notes || '').includes('колен')) client.notes = [client.notes, 'колено'].filter(Boolean).join('; ');
  if (/спин/i.test(text) && !String(client.notes || '').includes('спин')) client.notes = [client.notes, 'спина'].filter(Boolean).join('; ');

  if (t) {
    db.logs.push({
      id: uid(),
      clientId,
      date: today(),
      exercise: t.ex,
      sets: t.sets || '',
      reps: t.reps || '',
      weight: t.weight || '',
      pulse: '',
      comment: text
    });
  }

  if (m) {
    db.measurements.push({
      id: uid(),
      clientId,
      date: today(),
      weight: m.weight || '',
      fat: m.fat || '',
      waist: m.waist || ''
    });
    if (m.weight && !client.sw) client.sw = m.weight;
  }

  if (n) {
    db.nutrition.push({
      id: uid(),
      clientId,
      date: today(),
      calFact: n.calFact || '',
      calNorm: '',
      prot: n.prot || '',
      fat: n.fat || '',
      carb: n.carb || '',
      water: '',
      correction: '',
      reason: ''
    });
  }

  db.notes.push({ id: uid(), ts: new Date().toISOString(), clientId, text });
  writeDb(db);
  return { db, clientId, client };
}

bot.onText(/^\/start$/, (msg) => {
  bot.sendMessage(msg.chat.id, 'Готово. Пишите ФИО + тренировка / замеры / питание. Для отчета: `pdf Имя Фамилия` или `эксель Имя Фамилия`.');
});

bot.setMyCommands([]);

bot.on('voice', async (msg) => {
  try {
    await bot.sendMessage(msg.chat.id, '⏳ Принял голосовое. Расшифровываю и записываю в приложение...');
    const link = await bot.getFileLink(msg.voice.file_id);
    const resp = await fetch(link);
    if (!resp.ok) throw new Error('Не удалось скачать voice из Telegram');
    const buf = Buffer.from(await resp.arrayBuffer());
    const tmpPath = path.join(TMP_DIR, `${Date.now()}-${msg.voice.file_unique_id}.ogg`);
    fs.writeFileSync(tmpPath, buf);
    const { stdout } = await execFileAsync(STT_PY, [STT_SCRIPT, tmpPath], { maxBuffer: 10 * 1024 * 1024 });
    const transcript = String(stdout || '').trim();
    try { fs.unlinkSync(tmpPath); } catch {}
    if (!transcript) return bot.sendMessage(msg.chat.id, '❌ Не удалось распознать речь. Попробуйте еще раз или напишите текстом.');
    const result = upsertClientByText(transcript, msg.chat.id);
    if (result) return bot.sendMessage(msg.chat.id, `🎤 Расшифровка:
${transcript}

✅ Сохранено в приложение.

${clientCard(result.db, result.clientId, result.client)}`);
    return bot.sendMessage(msg.chat.id, `🎤 Расшифровка:
${transcript}

⚠️ Голос распознан недостаточно надежно. Не сохранил в приложение. Пришлите текстом: Имя Фамилия + данные.`);
  } catch (e) {
    console.error('Voice STT error:', e);
    return bot.sendMessage(msg.chat.id, '❌ Ошибка обработки голосового. Пока можно написать текстом.');
  }
});

bot.on('text', (msg) => {
  const text = (msg.text || '').trim();
  if (!text) return;

  const pdfCmd = text.match(/^(?:pdf|пдф)\s+(.+)$/i);
  if (pdfCmd) return void sendClientReport(msg.chat.id, 'pdf', pdfCmd[1].trim());

  const excelCmd = text.match(/^(?:excel|xlsx|эксель)\s+(.+)$/i);
  if (excelCmd) return void sendClientReport(msg.chat.id, 'excel', excelCmd[1].trim());

  if (text.startsWith('/')) {
    if (text === '/start') return;
    return bot.sendMessage(msg.chat.id, 'Команды отключены. Пишите обычным текстом — я сам сохраню данные в приложение.');
  }

  const db = readDb();
  const fioOnly = extractFio(text);
  if (fioOnly && text.split(' ').length <= 3) {
    const found = findClientEntry(db, fioOnly);
    if (found) {
      const [clientId, client] = found;
      setChatClientId(msg.chat.id, clientId);
      return bot.sendMessage(msg.chat.id, clientCard(db, clientId, client));
    }
  }

  if (/калор|ккал|питан/i.test(text)) {
    const k = calcKcal(text);
    if (!k) return bot.sendMessage(msg.chat.id, 'Для калоража дайте 3 числа: вес, рост, возраст. Пример: "ккал 82 180 34 сушка"');
    return bot.sendMessage(msg.chat.id, `Базовый калораж: ${k.kcal} ккал/сутки (цель: ${k.goal}).`);
  }

  const result = upsertClientByText(text, msg.chat.id);
  if (result) return bot.sendMessage(msg.chat.id, `Принял и сохранил в приложение.\n\n${clientCard(result.db, result.clientId, result.client)}`);

  bot.sendMessage(msg.chat.id, 'Принял. Напишите ФИО + данные тренировки, замеров или питания.');
});

app.get('/', (_req, res) => {
  res.send(`<!doctype html><html><head><meta charset="utf-8"/><title>RA_AI FitTracker</title>
  <style>body{font-family:Arial;padding:40px;text-align:center}h1{color:#333}a{color:#0066cc;text-decoration:none}</style></head>
  <body><h1>🏋️ RA_AI FitTracker</h1>
  <p>Telegram-бот для фитнес-тренеров</p>
  <p><a href="https://t.me/RA_AI_TRAINER_BOT" target="_blank">Открыть бот в Telegram</a></p>
  <p><a href="/panel">Панель управления</a> | <a href="/health">Health check</a></p>
  </body></html>`);
});

app.get('/health', (_req, res) => res.json({ ok: true }));
app.get('/panel', (_req, res) => {
  const db = readDb();
  const clients = Object.values(db.clients || {});
  const rows = clients.map((c) => `<tr><td>${c.fname || ''} ${c.lname || ''}</td><td>${c.goal || ''}</td><td>${c.notes || ''}</td><td>${c.startDate || ''}</td></tr>`).join('');
  res.send(`<!doctype html><html><head><meta charset="utf-8"/><title>RA_AI_TRAINER_BOT Panel</title>
  <style>body{font-family:Arial;padding:20px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ddd;padding:8px}th{background:#f4f4f4}</style></head>
  <body><h2>RA_AI_TRAINER_BOT — панель</h2>
  <p>Клиентов: ${clients.length} | Логов: ${(db.logs || []).length}</p>
  <table><thead><tr><th>ФИО</th><th>Цель</th><th>Заметки</th><th>Старт</th></tr></thead><tbody>${rows}</tbody></table>
  </body></html>`);
});

const PORT = process.env.PORT || 3210;
bot.setWebHook(WEBHOOK_URL);
app.post(`/bot${TOKEN}`, (req, res) => {
  bot.processUpdate(req.body);
  res.sendStatus(200);
});

app.listen(PORT, '127.0.0.1', () => {
  console.log(`Panel on :${PORT}/panel`);
  console.log(`Webhook set: ${WEBHOOK_URL.replace(/bot\d+:[A-Za-z0-9_-]+/, 'bot<redacted>')}`);
});
console.log('RA_AI_TRAINER_BOT started (WEBHOOK MODE)');