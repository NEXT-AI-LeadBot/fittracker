import express from 'express';
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { fileURLToPath } from 'url';
import { execFileSync } from 'child_process';
import ExcelJS from 'exceljs';
import nodemailer from 'nodemailer';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_DIR = path.join(__dirname, '..', 'app');
const app = express();
app.use(express.json());
app.use('/app', express.static(APP_DIR));

// Email transporter (используем Gmail SMTP)
const transporter = nodemailer.createTransport({
  service: 'gmail',
  auth: {
    user: process.env.EMAIL_USER || '89015343425ra@gmail.com',
    pass: process.env.EMAIL_PASS || '' // заполнить App Password
  }
});

const USERS_FILE = path.join(__dirname, 'users.json');
const DATA_FILE = path.join(__dirname, 'data.json');
const SESSION_COOKIE = 'fittracker_session';
const SESSION_SECRET = process.env.SESSION_SECRET || 'fittracker-local-session-secret';

// Инициализация файлов
if (!fs.existsSync(USERS_FILE)) {
  fs.writeFileSync(USERS_FILE, JSON.stringify({
    users: [
      {
        id: 1,
        login: 'admin',
        password_hash: hashPassword('admin2026'),
        name: 'Администратор',
        is_superadmin: true,
        paid_until: '2099-12-31',
        active: true
      }
    ]
  }, null, 2));
}

if (!fs.existsSync(DATA_FILE)) {
  fs.writeFileSync(DATA_FILE, JSON.stringify({
    clients: {},
    logs: [],
    measurements: [],
    nutrition: [],
    notes: []
  }, null, 2));
}

function hashPassword(password) {
  return crypto.createHash('sha256').update(password).digest('hex');
}

function readUsers() {
  return JSON.parse(fs.readFileSync(USERS_FILE, 'utf8'));
}

function writeUsers(data) {
  fs.writeFileSync(USERS_FILE, JSON.stringify(data, null, 2));
}

function normalizeData(data = {}) {
  const clients = Array.isArray(data.clients)
    ? Object.fromEntries(data.clients.map(c => [c.id, c]))
    : (data.clients || {});
  const rawLogs = Array.isArray(data.logs) ? data.logs : [];
  const rawWorkouts = Array.isArray(data.workouts) ? data.workouts : [];
  const workouts = rawWorkouts.length ? rawWorkouts : rawLogs;
  const logs = rawLogs.length ? rawLogs : workouts;
  const rawMeasurements = Array.isArray(data.measurements) ? data.measurements : [];
  const rawMeasures = Array.isArray(data.measures) ? data.measures : [];
  const measures = rawMeasures.length ? rawMeasures : rawMeasurements;
  const measurements = rawMeasurements.length ? rawMeasurements : measures;
  return {
    ...data,
    clients,
    logs,
    workouts,
    measurements,
    measures,
    nutrition: Array.isArray(data.nutrition) ? data.nutrition : [],
    notes: Array.isArray(data.notes) ? data.notes : []
  };
}

function readData() {
  return normalizeData(JSON.parse(fs.readFileSync(DATA_FILE, 'utf8')));
}

function writeData(data) {
  fs.writeFileSync(DATA_FILE, JSON.stringify(normalizeData(data), null, 2));
}

function parseCookies(req) {
  const header = req.headers.cookie || '';
  return Object.fromEntries(header.split(';').map(part => part.trim()).filter(Boolean).map(part => {
    const idx = part.indexOf('=');
    return idx === -1 ? [part, ''] : [part.slice(0, idx), decodeURIComponent(part.slice(idx + 1))];
  }));
}

function signSession(payload) {
  const body = Buffer.from(JSON.stringify(payload)).toString('base64url');
  const sig = crypto.createHmac('sha256', SESSION_SECRET).update(body).digest('base64url');
  return `${body}.${sig}`;
}

function verifySession(token) {
  if (!token || !token.includes('.')) return null;
  const [body, sig] = token.split('.', 2);
  const expected = crypto.createHmac('sha256', SESSION_SECRET).update(body).digest('base64url');
  if (sig != expected) return null;
  try {
    return JSON.parse(Buffer.from(body, 'base64url').toString('utf8'));
  } catch {
    return null;
  }
}

function setSessionCookie(res, user) {
  const token = signSession({
    id: user.id,
    login: user.login,
    name: user.name,
    is_superadmin: !!user.is_superadmin,
    paid_until: user.paid_until
  });
  res.setHeader('Set-Cookie', `${SESSION_COOKIE}=${token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${60 * 60 * 24 * 30}`);
}

function clearSessionCookie(res) {
  res.setHeader('Set-Cookie', `${SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`);
}

function getSessionUser(req) {
  const cookies = parseCookies(req);
  const session = verifySession(cookies[SESSION_COOKIE]);
  if (!session) return null;
  const users = readUsers();
  const user = users.users.find(u => u.id === session.id && u.login === session.login);
  if (!user || !user.active) return null;
  const today = new Date().toISOString().split('T')[0];
  if (user.paid_until < today) return null;
  return user;
}

function requireAuth(req, res, next) {
  const user = getSessionUser(req);
  if (!user) return res.status(401).json({ error: 'Не авторизован' });
  req.currentUser = user;
  next();
}

function requireAdmin(req, res, next) {
  const user = getSessionUser(req);
  if (!user) return res.status(401).json({ error: 'Не авторизован' });
  if (!user.is_superadmin) return res.status(403).json({ error: 'Недостаточно прав' });
  req.currentUser = user;
  next();
}

// CORS
app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE');
  res.header('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  if (req.method === 'OPTIONS') return res.sendStatus(200);
  next();
});

// POST /api/login
app.post('/api/login', (req, res) => {
  const { login, password } = req.body;
  if (!login || !password) {
    return res.status(400).json({ error: 'Логин и пароль обязательны' });
  }

  const users = readUsers();
  const user = users.users.find(u => u.login === login);

  if (!user) {
    return res.status(401).json({ error: 'Неверный логин или пароль' });
  }

  if (!user.active) {
    return res.status(403).json({ error: 'Доступ отключён. Обратитесь к администратору.' });
  }

  const hash = hashPassword(password);
  if (user.password_hash !== hash) {
    return res.status(401).json({ error: 'Неверный логин или пароль' });
  }

  const today = new Date().toISOString().split('T')[0];
  if (user.paid_until < today) {
    return res.status(403).json({ error: 'Подписка истекла. Продлите доступ.' });
  }

  setSessionCookie(res, user);
  res.json({
    name: user.name,
    is_superadmin: user.is_superadmin || false,
    paid_until: user.paid_until
  });
});

app.get('/api/me', (req, res) => {
  const user = getSessionUser(req);
  if (!user) {
    return res.status(401).json({ error: 'Не авторизован' });
  }
  res.json({
    id: user.id,
    login: user.login,
    name: user.name,
    is_superadmin: !!user.is_superadmin,
    paid_until: user.paid_until
  });
});

app.post('/api/logout', (_req, res) => {
  clearSessionCookie(res);
  res.json({ ok: true });
});

app.get('/', (_req, res) => {
  res.redirect('/panel');
});

app.get('/panel', (_req, res) => {
  res.sendFile(path.join(APP_DIR, 'index.html'));
});

// GET /api/data
app.get('/api/data', requireAuth, (req, res) => {
  const data = readData();
  res.json({
    ...data,
    clients: Object.values(data.clients || {})
  });
});

// POST /api/data
app.post('/api/data', requireAdmin, (req, res) => {
  writeData(req.body);
  res.json({ ok: true });
});

// POST /api/data/sync (автосохранение из интерфейса)
app.post('/api/data/sync', requireAdmin, (req, res) => {
  try {
    writeData(req.body);
    res.json({ ok: true });
  } catch (e) {
    console.error('Sync error:', e);
    res.status(500).json({ error: 'Ошибка синхронизации' });
  }
});

// POST /api/admin/users (список пользователей)
app.post('/api/admin/users', requireAdmin, (req, res) => {
  const users = readUsers();
  res.json(users.users.map(u => ({
    id: u.id,
    login: u.login,
    name: u.name,
    is_superadmin: u.is_superadmin,
    paid_until: u.paid_until,
    active: u.active
  })));
});

// POST /api/admin/change-password
app.post('/api/admin/change-password', requireAdmin, (req, res) => {
  const { user_id, new_password } = req.body;
  if (!user_id || !new_password) {
    return res.status(400).json({ error: 'user_id и new_password обязательны' });
  }

  const users = readUsers();
  const user = users.users.find(u => u.id === user_id);
  if (!user) {
    return res.status(404).json({ error: 'Пользователь не найден' });
  }

  user.password_hash = hashPassword(new_password);
  writeUsers(users);
  res.json({ ok: true, message: `Пароль для ${user.login} изменён` });
});

// POST /api/admin/toggle-user
app.post('/api/admin/toggle-user', requireAdmin, (req, res) => {
  const { user_id } = req.body;
  if (!user_id) {
    return res.status(400).json({ error: 'user_id обязателен' });
  }

  const users = readUsers();
  const user = users.users.find(u => u.id === user_id);
  if (!user) {
    return res.status(404).json({ error: 'Пользователь не найден' });
  }

  user.active = !user.active;
  writeUsers(users);
  res.json({ ok: true, active: user.active, message: `${user.login} ${user.active ? 'включён' : 'отключён'}` });
});

// POST /api/admin/update-expiry
app.post('/api/admin/update-expiry', requireAdmin, (req, res) => {
  const { user_id, paid_until } = req.body;
  if (!user_id || !paid_until) {
    return res.status(400).json({ error: 'user_id и paid_until обязательны' });
  }

  const users = readUsers();
  const user = users.users.find(u => u.id === user_id);
  if (!user) {
    return res.status(404).json({ error: 'Пользователь не найден' });
  }

  user.paid_until = paid_until;
  writeUsers(users);
  res.json({ ok: true, paid_until: user.paid_until });
});

// POST /api/admin/create-user
app.post('/api/admin/create-user', requireAdmin, (req, res) => {
  const { login, password, name, paid_until } = req.body;
  if (!login || !password || !name) {
    return res.status(400).json({ error: 'login, password, name обязательны' });
  }

  const users = readUsers();
  if (users.users.find(u => u.login === login)) {
    return res.status(400).json({ error: 'Логин уже занят' });
  }

  const newUser = {
    id: Math.max(...users.users.map(u => u.id)) + 1,
    login,
    password_hash: hashPassword(password),
    name,
    is_superadmin: false,
    paid_until: paid_until || '2026-12-31',
    active: true
  };

  users.users.push(newUser);
  writeUsers(users);
  res.json({ ok: true, user: { id: newUser.id, login: newUser.login, name: newUser.name } });
});

// Helpers for fittracker_pro_final export
function getAllClients(data) {
  return Array.isArray(data.clients) ? data.clients : Object.values(data.clients || {});
}

function getMeasurements(data, clientId) {
  const arr = data.measurements || data.measures || [];
  return arr.filter(m => String(m.clientId) === String(clientId)).sort((a, b) => String(a.date || '').localeCompare(String(b.date || '')));
}

function getWorkoutSessions(data, clientId) {
  const flat = [];
  const logs = data.logs || [];
  logs.filter(w => String(w.clientId) === String(clientId)).forEach(w => {
    flat.push({
      date: w.date || '',
      exercise: w.exercise || '—',
      muscle: w.muscle || '—',
      sets: w.sets || '—',
      reps: w.reps || '—',
      weight: w.weight || '—',
      prevWeight: w.prevWeight || '—',
      delta: (w.prevWeight && w.weight) ? Number(w.weight) - Number(w.prevWeight) : null,
      duration: w.duration || '—',
      hr: w.pulse || w.hr || '—',
      type: w.type || '—',
      feel: w.feel || '—',
      notes: w.comment || w.notes || '—',
    });
  });
  const workouts = data.workouts || [];
  workouts.filter(w => String(w.clientId) === String(clientId)).forEach(w => {
    const exercises = Array.isArray(w.exercises) && w.exercises.length ? w.exercises : [{}];
    exercises.forEach(e => {
      flat.push({
        date: w.date || '',
        exercise: e.name || w.exercise || '—',
        muscle: e.muscle || '—',
        sets: e.sets || w.sets || '—',
        reps: e.reps || w.reps || '—',
        weight: e.weight || w.weight || '—',
        prevWeight: e.prevWeight || w.prevWeight || '—',
        delta: (e.prevWeight && e.weight) ? Number(e.weight) - Number(e.prevWeight) : null,
        duration: w.duration || '—',
        hr: w.hr || w.pulse || '—',
        type: w.type || '—',
        feel: w.feel || '—',
        notes: e.note || w.notes || '—',
      });
    });
  });
  return flat.sort((a, b) => String(a.date || '').localeCompare(String(b.date || '')));
}

function getNutritionEntries(data, clientId) {
  const arr = data.nutrition || [];
  return arr.filter(n => String(n.clientId) === String(clientId)).sort((a, b) => String(a.date || '').localeCompare(String(b.date || '')));
}

function goalLabel(goal) {
  if (goal === 'loss') return '📉 Похудение';
  if (goal === 'gain') return '📈 Набор массы';
  return '⚖️ Поддержание';
}

function calcProgress(start, goal, current) {
  if ([start, goal, current].some(v => v === undefined || v === null || v === '' || Number.isNaN(Number(v)))) return '—';
  const total = Math.abs(Number(start) - Number(goal));
  if (!total) return '0.0%';
  const done = Math.abs(Number(start) - Number(current));
  return `${Math.max(0, Math.min(100, (done / total) * 100)).toFixed(1)}%`;
}

function calcStatus(delta, goal) {
  if (delta === null || delta === undefined || delta === '—') return '🏁 Старт';
  if (goal === 'gain') return Number(delta) > 0 ? '⬆️ Вырос' : Number(delta) < 0 ? '⬇️ Снизился' : '➖ Без изменений';
  return Number(delta) < 0 ? '✅ Снизился' : Number(delta) > 0 ? '⬆️ Вырос' : '➖ Без изменений';
}

function calcNutritionTargets(client, currentWeight) {
  const w = Number(currentWeight || client.sw || 0);
  const h = Number(client.height || 0);
  const age = Number(client.age || 0);
  const activity = Number(client.activity || 1.4);
  const isFemale = String(client.gender || '').toLowerCase().startsWith('ж');
  const bmr = w && h && age ? ((10 * w) + (6.25 * h) - (5 * age) + (isFemale ? -161 : 5)) * activity : 0;
  const kcal = Math.round(client.goal === 'loss' ? bmr - 500 : client.goal === 'gain' ? bmr + 300 : bmr) || 0;
  const protein = w ? Math.round(w * (client.goal === 'loss' ? 2.2 : 2.0)) : 0;
  const fat = w ? Math.round(w) : 0;
  const carb = kcal && protein ? Math.max(0, Math.round((kcal - protein * 4 - fat * 9) / 4)) : 0;
  return { tdee: Math.round(bmr) || 0, kcal, protein, fat, carb };
}

function applyHeader(cell, text) {
  cell.value = text;
  cell.font = { bold: true };
}


// GET /api/export/pdf/:clientId
app.get('/api/export/pdf/:clientId', requireAuth, (req, res) => {
  try {
    const selectedClientId = req.params.clientId;
    const data = readData();
    const clients = getAllClients(data);
    const selected = clients.find(c => String(c.id) === String(selectedClientId));
    if (!selected) {
      return res.status(404).json({ error: 'Клиент не найден. Создайте клиента в интерфейсе.' });
    }

    const scriptPath = path.join(__dirname, 'export_fittracker_pdf.py');
    const tmpDir = path.join(__dirname, 'tmp');
    const rawName = `FitTracker_${selected.fname || 'client'}_${selected.lname || ''}_${new Date().toISOString().split('T')[0]}.pdf`.replace(/\s+/g, '_');
    const asciiName = rawName.replace(/[^A-Za-z0-9._-]/g, '_');
    const datedName = rawName;
    const outPath = path.join(tmpDir, datedName);
    fs.mkdirSync(tmpDir, { recursive: true });

    execFileSync('python3', [scriptPath, DATA_FILE, String(selectedClientId), outPath], {
      cwd: __dirname,
      stdio: ['ignore', 'pipe', 'pipe']
    });

    res.setHeader('Content-Type', 'application/pdf');
    res.setHeader('Content-Disposition', `attachment; filename="${asciiName}"; filename*=UTF-8''${encodeURIComponent(datedName)}`);
    res.download(outPath, asciiName, (err) => {
      try { fs.unlinkSync(outPath); } catch {}
      if (err && !res.headersSent) {
        res.status(500).json({ error: 'Ошибка выдачи PDF' });
      }
    });
  } catch (e) {
    console.error('PDF export error:', e);
    const details = e?.stderr ? String(e.stderr) : String(e);
    res.status(500).json({ error: 'Ошибка генерации PDF', details });
  }
});

// GET /api/export/excel/:clientId
app.get('/api/export/excel/:clientId', requireAuth, async (req, res) => {
  try {
    const selectedClientId = req.params.clientId;
    const data = readData();
    const clients = getAllClients(data);
    const selected = clients.find(c => String(c.id) === String(selectedClientId));
    if (!selected) {
      return res.status(404).json({ error: 'Клиент не найден. Создайте клиента в интерфейсе.' });
    }

    const templatePath = path.join(__dirname, '..', 'templates', 'fittracker_pro_final.xlsx');
    const scriptPath = path.join(__dirname, 'export_fittracker_template.py');
    const tmpDir = path.join(__dirname, 'tmp');
    const rawName = `FitTracker_${selected.fname || 'client'}_${selected.lname || ''}_${new Date().toISOString().split('T')[0]}.xlsx`.replace(/\s+/g, '_');
    const asciiName = rawName.replace(/[^A-Za-z0-9._-]/g, '_');
    const datedName = rawName;
    const outPath = path.join(tmpDir, `${Date.now()}_${datedName}`);
    fs.mkdirSync(tmpDir, { recursive: true });

    execFileSync('python3', [scriptPath, templatePath, DATA_FILE, outPath, String(selectedClientId)], {
      cwd: __dirname,
      stdio: ['ignore', 'pipe', 'pipe']
    });

    res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
    res.setHeader('Content-Disposition', `attachment; filename="${asciiName}"; filename*=UTF-8''${encodeURIComponent(datedName)}`);
    res.download(outPath, asciiName, (err) => {
      try { fs.unlinkSync(outPath); } catch {}
      if (err && !res.headersSent) {
        res.status(500).json({ error: 'Ошибка выдачи Excel' });
      }
    });
  } catch (e) {
    console.error('Excel export error:', e);
    const details = e?.stderr ? String(e.stderr) : String(e);
    res.status(500).json({ error: 'Ошибка генерации Excel', details });
  }
});

// POST /api/export/email/:clientId (отправка Excel на почту)
app.post('/api/export/email/:clientId', requireAdmin, async (req, res) => {
  try {
    const clientId = req.params.clientId;
    const { email } = req.body;
    
    // По умолчанию отправляем на почту тренера
    const targetEmail = email || '89015343425ra@gmail.com';
    
    const data = readData();
    const clientsArray = Object.values(data.clients || {});
    const client = clientsArray.find(c => String(c.id) === String(clientId)) || data.clients[clientId];
    
    if (!client) {
      return res.status(404).json({ error: 'Клиент не найден. Создайте клиента в интерфейсе.' });
    }

    // Генерация Excel
    const workbook = new ExcelJS.Workbook();
    const sheet = workbook.addWorksheet('FitTracker');
    
    sheet.mergeCells('A1:H1');
    const titleRow = sheet.getCell('A1');
    titleRow.value = `FitTracker PRO — ${client.fname} ${client.lname}`;
    titleRow.font = { size: 16, bold: true };
    titleRow.alignment = { horizontal: 'center', vertical: 'middle' };
    titleRow.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE2FF4D' } };
    sheet.getRow(1).height = 30;

    sheet.addRow([]);
    sheet.addRow(['ПРОФИЛЬ КЛИЕНТА']);
    sheet.getCell('A3').font = { bold: true, size: 12 };
    sheet.addRow(['Имя', `${client.fname} ${client.lname}`]);
    sheet.addRow(['Возраст', client.age || '—']);
    sheet.addRow(['Рост', client.height ? `${client.height} см` : '—']);
    sheet.addRow(['Цель', client.goal || '—']);
    sheet.addRow([]);

    const measurements = data.measurements?.filter(m => String(m.clientId) === String(clientId)) || [];
    if (measurements.length > 0) {
      sheet.addRow(['ЗАМЕРЫ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Вес (кг)', '% жира', 'Талия (см)', 'Бёдра (см)', 'Грудь (см)']);
      measurements.forEach(m => {
        sheet.addRow([m.date, m.weight || '—', m.fat || '—', m.waist || '—', m.hips || '—', m.chest || '—']);
      });
      sheet.addRow([]);
    }

    const workouts = data.logs?.filter(l => String(l.clientId) === String(clientId)) || [];
    if (workouts.length > 0) {
      sheet.addRow(['ТРЕНИРОВКИ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Упражнение', 'Подходы', 'Повторы', 'Вес (кг)']);
      workouts.forEach(w => {
        sheet.addRow([w.date, w.exercise || '—', w.sets || '—', w.reps || '—', w.weight || '—']);
      });
    }

    sheet.columns.forEach((col, i) => { col.width = i === 0 ? 15 : 12; });

    const buffer = await workbook.xlsx.writeBuffer();
    const filename = `FitTracker_${client.fname}_${client.lname}.xlsx`;

    // Отправка на email
    await transporter.sendMail({
      from: '89015343425ra@gmail.com',
      to: targetEmail,
      subject: `📊 FitTracker PRO — ${client.fname} ${client.lname}`,
      text: `Отчёт по клиенту: ${client.fname} ${client.lname}\n\nФайл во вложении.`,
      attachments: [
        {
          filename: filename,
          content: buffer
        }
      ]
    });

    res.json({ ok: true, message: `Excel отправлен на ${targetEmail}` });
  } catch (e) {
    console.error('Email send error:', e);
    res.status(500).json({ error: e.message });
  }
});

// POST /api/export/send/:clientId (отправка Excel клиенту в Telegram)
app.post('/api/export/send/:clientId', requireAdmin, async (req, res) => {
  try {
    const clientId = req.params.clientId;
    const { telegram_id } = req.body; // ID чата клиента в Telegram
    
    if (!telegram_id) {
      return res.status(400).json({ error: 'Укажите Telegram ID клиента' });
    }
    
    const data = readData();
    const clientsArray = Object.values(data.clients || {});
    const client = clientsArray.find(c => String(c.id) === String(clientId)) || data.clients[clientId];
    
    if (!client) {
      return res.status(404).json({ error: 'Клиент не найден' });
    }

    // Генерация Excel (тот же код что в /api/export/excel)
    const workbook = new ExcelJS.Workbook();
    const sheet = workbook.addWorksheet('FitTracker');
    
    sheet.mergeCells('A1:H1');
    const titleRow = sheet.getCell('A1');
    titleRow.value = `FitTracker PRO — ${client.fname} ${client.lname}`;
    titleRow.font = { size: 16, bold: true };
    titleRow.alignment = { horizontal: 'center', vertical: 'middle' };
    titleRow.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE2FF4D' } };
    sheet.getRow(1).height = 30;

    sheet.addRow([]);
    sheet.addRow(['ПРОФИЛЬ КЛИЕНТА']);
    sheet.getCell('A3').font = { bold: true, size: 12 };
    sheet.addRow(['Имя', `${client.fname} ${client.lname}`]);
    sheet.addRow(['Возраст', client.age || '—']);
    sheet.addRow(['Рост', client.height ? `${client.height} см` : '—']);
    sheet.addRow(['Цель', client.goal || '—']);
    sheet.addRow([]);

    const measurements = data.measurements?.filter(m => String(m.clientId) === String(clientId)) || [];
    if (measurements.length > 0) {
      sheet.addRow(['ЗАМЕРЫ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Вес (кг)', '% жира', 'Талия (см)', 'Бёдра (см)', 'Грудь (см)']);
      measurements.forEach(m => {
        sheet.addRow([m.date, m.weight || '—', m.fat || '—', m.waist || '—', m.hips || '—', m.chest || '—']);
      });
      sheet.addRow([]);
    }

    const workouts = data.logs?.filter(l => String(l.clientId) === String(clientId)) || [];
    if (workouts.length > 0) {
      sheet.addRow(['ТРЕНИРОВКИ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Упражнение', 'Подходы', 'Повторы', 'Вес (кг)']);
      workouts.forEach(w => {
        sheet.addRow([w.date, w.exercise || '—', w.sets || '—', w.reps || '—', w.weight || '—']);
      });
    }

    sheet.columns.forEach((col, i) => { col.width = i === 0 ? 15 : 12; });

    const buffer = await workbook.xlsx.writeBuffer();
    const filename = `FitTracker_${client.fname}_${client.lname}.xlsx`;
    
    // Сохраняем временный файл
    const tempPath = path.join(__dirname, filename);
    fs.writeFileSync(tempPath, buffer);

    // Отправка через Telegram Bot API
    const BOT_TOKEN = process.env.TELEGRAM_BOT_TOKEN;
    if (!BOT_TOKEN) throw new Error('TELEGRAM_BOT_TOKEN not set for backend');
    const FormData = (await import('form-data')).default;
    const form = new FormData();
    form.append('chat_id', telegram_id);
    form.append('document', fs.createReadStream(tempPath));
    form.append('caption', `📊 Ваш отчёт FitTracker PRO`);

    const response = await fetch(`https://api.telegram.org/bot${BOT_TOKEN}/sendDocument`, {
      method: 'POST',
      body: form
    });

    const result = await response.json();
    
    // Удаляем временный файл
    fs.unlinkSync(tempPath);

    if (!result.ok) {
      throw new Error(result.description || 'Ошибка отправки в Telegram');
    }

    res.json({ ok: true, message: 'Excel отправлен клиенту' });
  } catch (e) {
    console.error('Send Excel error:', e);
    res.status(500).json({ error: e.message });
  }
});

// ══════════════════════════════════════════════
// BOT ROUTES (без авторизации)
// ══════════════════════════════════════════════

// GET /api/bot/export/excel/:clientId (скачать Excel)
app.get('/api/bot/export/excel/:clientId', async (req, res) => {
  try {
    const clientId = req.params.clientId;
    const data = readData();
    const clientsArray = Object.values(data.clients || {});
    const client = clientsArray.find(c => String(c.id) === String(clientId)) || data.clients[clientId];
    
    if (!client) {
      return res.status(404).json({ error: 'Клиент не найден' });
    }

    // Генерация Excel (копия из /api/export/excel)
    const workbook = new ExcelJS.Workbook();
    const sheet = workbook.addWorksheet('FitTracker');
    
    sheet.mergeCells('A1:H1');
    const titleRow = sheet.getCell('A1');
    titleRow.value = `FitTracker PRO — ${client.fname} ${client.lname}`;
    titleRow.font = { size: 16, bold: true };
    titleRow.alignment = { horizontal: 'center', vertical: 'middle' };
    titleRow.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE2FF4D' } };
    sheet.getRow(1).height = 30;

    sheet.addRow([]);
    sheet.addRow(['ПРОФИЛЬ КЛИЕНТА']);
    sheet.getCell('A3').font = { bold: true, size: 12 };
    sheet.addRow(['Имя', `${client.fname} ${client.lname}`]);
    sheet.addRow(['Возраст', client.age || '—']);
    sheet.addRow(['Рост', client.height ? `${client.height} см` : '—']);
    sheet.addRow(['Цель', client.goal || '—']);
    sheet.addRow([]);

    const measurements = data.measurements?.filter(m => String(m.clientId) === String(clientId)) || [];
    if (measurements.length > 0) {
      sheet.addRow(['ЗАМЕРЫ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Вес (кг)', '% жира', 'Талия (см)', 'Бёдра (см)', 'Грудь (см)']);
      measurements.forEach(m => {
        sheet.addRow([m.date, m.weight || '—', m.fat || '—', m.waist || '—', m.hips || '—', m.chest || '—']);
      });
      sheet.addRow([]);
    }

    const workouts = data.logs?.filter(l => String(l.clientId) === String(clientId)) || [];
    if (workouts.length > 0) {
      sheet.addRow(['ТРЕНИРОВКИ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Упражнение', 'Подходы', 'Повторы', 'Вес (кг)']);
      workouts.forEach(w => {
        sheet.addRow([w.date, w.exercise || '—', w.sets || '—', w.reps || '—', w.weight || '—']);
      });
    }

    sheet.columns.forEach((col, i) => { col.width = i === 0 ? 15 : 12; });

    const buffer = await workbook.xlsx.writeBuffer();
    const filename = `FitTracker_${client.fname}_${client.lname}.xlsx`;
    const safeFilename = filename.replace(/[^a-zA-Z0-9._-]/g, '_');

    res.set('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
    res.set('Content-Disposition', `attachment; filename=${safeFilename}`);
    res.send(buffer);
  } catch (e) {
    console.error('Bot export error:', e);
    res.status(500).json({ error: e.message });
  }
});

// POST /api/bot/send/email/:clientId (отправить Excel на почту)
app.post('/api/bot/send/email/:clientId', async (req, res) => {
  try {
    const clientId = req.params.clientId;
    const { email } = req.body;
    
    if (!email) {
      return res.status(400).json({ error: 'Укажите email' });
    }
    
    const data = readData();
    const clientsArray = Object.values(data.clients || {});
    const client = clientsArray.find(c => String(c.id) === String(clientId)) || data.clients[clientId];
    
    if (!client) {
      return res.status(404).json({ error: 'Клиент не найден' });
    }

    // Генерация Excel
    const workbook = new ExcelJS.Workbook();
    const sheet = workbook.addWorksheet('FitTracker');
    
    sheet.mergeCells('A1:H1');
    const titleRow = sheet.getCell('A1');
    titleRow.value = `FitTracker PRO — ${client.fname} ${client.lname}`;
    titleRow.font = { size: 16, bold: true };
    titleRow.alignment = { horizontal: 'center', vertical: 'middle' };
    titleRow.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE2FF4D' } };
    sheet.getRow(1).height = 30;

    sheet.addRow([]);
    sheet.addRow(['ПРОФИЛЬ КЛИЕНТА']);
    sheet.getCell('A3').font = { bold: true, size: 12 };
    sheet.addRow(['Имя', `${client.fname} ${client.lname}`]);
    sheet.addRow(['Возраст', client.age || '—']);
    sheet.addRow(['Рост', client.height ? `${client.height} см` : '—']);
    sheet.addRow(['Цель', client.goal || '—']);
    sheet.addRow([]);

    const measurements = data.measurements?.filter(m => String(m.clientId) === String(clientId)) || [];
    if (measurements.length > 0) {
      sheet.addRow(['ЗАМЕРЫ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Вес (кг)', '% жира', 'Талия (см)', 'Бёдра (см)', 'Грудь (см)']);
      measurements.forEach(m => {
        sheet.addRow([m.date, m.weight || '—', m.fat || '—', m.waist || '—', m.hips || '—', m.chest || '—']);
      });
      sheet.addRow([]);
    }

    const workouts = data.logs?.filter(l => String(l.clientId) === String(clientId)) || [];
    if (workouts.length > 0) {
      sheet.addRow(['ТРЕНИРОВКИ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Упражнение', 'Подходы', 'Повторы', 'Вес (кг)']);
      workouts.forEach(w => {
        sheet.addRow([w.date, w.exercise || '—', w.sets || '—', w.reps || '—', w.weight || '—']);
      });
    }

    sheet.columns.forEach((col, i) => { col.width = i === 0 ? 15 : 12; });

    const buffer = await workbook.xlsx.writeBuffer();
    const filename = `FitTracker_${client.fname}_${client.lname}.xlsx`;

    // Отправка на email
    await transporter.sendMail({
      from: '89015343425ra@gmail.com',
      to: email,
      subject: `📊 FitTracker PRO — ${client.fname} ${client.lname}`,
      text: `Отчёт по клиенту: ${client.fname} ${client.lname}\n\nФайл во вложении.`,
      attachments: [
        {
          filename: filename,
          content: buffer
        }
      ]
    });

    res.json({ ok: true, message: `Excel отправлен на ${email}` });
  } catch (e) {
    console.error('Bot email error:', e);
    res.status(500).json({ error: e.message });
  }
});

// POST /api/bot/send/telegram/:clientId (отправить Excel в Telegram)
app.post('/api/bot/send/telegram/:clientId', async (req, res) => {
  try {
    const clientId = req.params.clientId;
    const { telegram_id } = req.body;
    
    if (!telegram_id) {
      return res.status(400).json({ error: 'Укажите Telegram ID' });
    }
    
    const data = readData();
    const clientsArray = Object.values(data.clients || {});
    const client = clientsArray.find(c => String(c.id) === String(clientId)) || data.clients[clientId];
    
    if (!client) {
      return res.status(404).json({ error: 'Клиент не найден' });
    }

    // Генерация Excel
    const workbook = new ExcelJS.Workbook();
    const sheet = workbook.addWorksheet('FitTracker');
    
    sheet.mergeCells('A1:H1');
    const titleRow = sheet.getCell('A1');
    titleRow.value = `FitTracker PRO — ${client.fname} ${client.lname}`;
    titleRow.font = { size: 16, bold: true };
    titleRow.alignment = { horizontal: 'center', vertical: 'middle' };
    titleRow.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE2FF4D' } };
    sheet.getRow(1).height = 30;

    sheet.addRow([]);
    sheet.addRow(['ПРОФИЛЬ КЛИЕНТА']);
    sheet.getCell('A3').font = { bold: true, size: 12 };
    sheet.addRow(['Имя', `${client.fname} ${client.lname}`]);
    sheet.addRow(['Возраст', client.age || '—']);
    sheet.addRow(['Рост', client.height ? `${client.height} см` : '—']);
    sheet.addRow(['Цель', client.goal || '—']);
    sheet.addRow([]);

    const measurements = data.measurements?.filter(m => String(m.clientId) === String(clientId)) || [];
    if (measurements.length > 0) {
      sheet.addRow(['ЗАМЕРЫ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Вес (кг)', '% жира', 'Талия (см)', 'Бёдра (см)', 'Грудь (см)']);
      measurements.forEach(m => {
        sheet.addRow([m.date, m.weight || '—', m.fat || '—', m.waist || '—', m.hips || '—', m.chest || '—']);
      });
      sheet.addRow([]);
    }

    const workouts = data.logs?.filter(l => String(l.clientId) === String(clientId)) || [];
    if (workouts.length > 0) {
      sheet.addRow(['ТРЕНИРОВКИ']);
      sheet.getCell(`A${sheet.rowCount}`).font = { bold: true, size: 12 };
      sheet.addRow(['Дата', 'Упражнение', 'Подходы', 'Повторы', 'Вес (кг)']);
      workouts.forEach(w => {
        sheet.addRow([w.date, w.exercise || '—', w.sets || '—', w.reps || '—', w.weight || '—']);
      });
    }

    sheet.columns.forEach((col, i) => { col.width = i === 0 ? 15 : 12; });

    const buffer = await workbook.xlsx.writeBuffer();
    const filename = `FitTracker_${client.fname}_${client.lname}.xlsx`;
    const tempPath = path.join('/tmp', filename);
    fs.writeFileSync(tempPath, buffer);

    // Отправка в Telegram
    const BOT_TOKEN = process.env.TELEGRAM_BOT_TOKEN || '8688971227:AAHaZD-33yG90OIL5_CTbnQVyxiHNFOV4aQ';
    if (!BOT_TOKEN) throw new Error('TELEGRAM_BOT_TOKEN not set');
    
    const FormData = (await import('form-data')).default;
    const form = new FormData();
    form.append('chat_id', telegram_id);
    form.append('document', fs.createReadStream(tempPath));
    form.append('caption', `📊 Ваш отчёт FitTracker PRO`);

    const response = await fetch(`https://api.telegram.org/bot${BOT_TOKEN}/sendDocument`, {
      method: 'POST',
      body: form
    });

    const result = await response.json();
    fs.unlinkSync(tempPath);

    if (!result.ok) {
      throw new Error(result.description || 'Ошибка отправки');
    }

    res.json({ ok: true, message: 'Excel отправлен в Telegram' });
  } catch (e) {
    console.error('Bot Telegram error:', e);
    res.status(500).json({ error: e.message });
  }
});

// ══════════════════════════════════════════════
// REMINDERS & MAILING SYSTEM
// ══════════════════════════════════════════════

const BOT_TOKEN = process.env.TELEGRAM_BOT_TOKEN || '8688971227:AAHaZD-33yG90OIL5_CTbnQVyxiHNFOV4aQ';

async function sendTelegramMessage(chatId, text) {
  try {
    const response = await fetch(`https://api.telegram.org/bot${BOT_TOKEN}/sendMessage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chat_id: chatId, text: text })
    });
    return await response.json();
  } catch (e) {
    console.error(`❌ Ошибка отправки Telegram: ${e.message}`);
    return null;
  }
}

async function sendEmailNotification(email, subject, text) {
  try {
    await transporter.sendMail({
      from: '89015343425ra@gmail.com',
      to: email,
      subject: subject,
      text: text,
      html: `<p>${text.replace(/\n/g, '<br>')}</p>`
    });
    return true;
  } catch (e) {
    console.error(`❌ Ошибка отправки Email: ${e.message}`);
    return false;
  }
}

// Ежедневная проверка напоминаний (каждый день в 09:00)
setInterval(() => {
  const now = new Date();
  const hour = now.getHours();
  const minute = now.getMinutes();
  
  // Запускаем только один раз в день в 09:00
  if (hour !== 9 || minute !== 0) return;
  
  const data = readData();
  const today = new Date().toISOString().split('T')[0];
  
  console.log(`🔔 Проверка напоминаний на ${today}...`);
  
  // Проверяем каждого клиента
  Object.values(data.clients || {}).forEach(client => {
    // 1. Напоминание о тренировке
    const workouts = data.logs?.filter(w => 
      String(w.clientId) === String(client.id) && 
      w.date === today
    ) || [];
    
    if (workouts.length > 0 && client.telegram_id) {
      const msg = `🏋️ Напоминание о тренировке!\n\nДобрый день, ${client.fname}!\n\nСегодня у вас запланирована тренировка.\n\nУпражнений: ${workouts.length}\n\nНе забудьте приготовиться! 💪`;
      sendTelegramMessage(client.telegram_id, msg);
      
      if (client.email) {
        sendEmailNotification(client.email, '🏋️ Напоминание о тренировке', msg);
      }
    }
    
    // 2. Еженедельный отчёт (каждый понедельник)
    const dayOfWeek = now.getDay();
    if (dayOfWeek === 1 && client.telegram_id) { // Понедельник
      const msg = `📊 Ваш еженедельный отчёт готов!\n\n${client.fname}, ваша статистика за неделю доступна.\n\nСкачайте отчёт командой /excel в боте @RA_AI_TRAINER_BOT\n\n💪 Продолжайте в том же духе!`;
      sendTelegramMessage(client.telegram_id, msg);
    }
  });
}, 60000); // Проверяем каждую минуту

// Рассылка писем по расписанию
app.post('/api/mailing/send', requireAdmin, async (req, res) => {
  try {
    const { client_ids, subject, message, send_telegram, send_email } = req.body;
    const data = readData();
    let sent = 0;
    let failed = 0;
    
    for (const clientId of client_ids) {
      const clientsArray = Object.values(data.clients || {});
      const client = clientsArray.find(c => String(c.id) === String(clientId)) || data.clients[clientId];
      
      if (!client) continue;
      
      const personalizedMsg = message
        .replace('{{name}}', client.fname)
        .replace('{{fullname}}', `${client.fname} ${client.lname}`)
        .replace('{{age}}', client.age || '');
      
      if (send_telegram && client.telegram_id) {
        const result = await sendTelegramMessage(client.telegram_id, personalizedMsg);
        if (result?.ok) sent++;
        else failed++;
      }
      
      if (send_email && client.email) {
        const result = await sendEmailNotification(client.email, subject, personalizedMsg);
        if (result) sent++;
        else failed++;
      }
    }
    
    res.json({ ok: true, sent, failed, message: `Отправлено: ${sent}, ошибок: ${failed}` });
  } catch (e) {
    console.error('Mailing error:', e);
    res.status(500).json({ error: e.message });
  }
});

// Получить список напоминаний
app.get('/api/mailing/reminders', requireAuth, (req, res) => {
  const data = readData();
  const today = new Date().toISOString().split('T')[0];
  
  const reminders = [];
  Object.values(data.clients || {}).forEach(client => {
    const workouts = data.logs?.filter(w => 
      String(w.clientId) === String(client.id) && 
      w.date === today
    ) || [];
    
    if (workouts.length > 0) {
      reminders.push({
        client: client,
        type: 'workout',
        count: workouts.length,
        sent: client.last_reminder_sent === today
      });
    }
  });
  
  res.json(reminders);
});

const PORT = process.env.PORT || 3211;
app.listen(PORT, '127.0.0.1', () => console.log(`FitTracker API running on :${PORT}`));
