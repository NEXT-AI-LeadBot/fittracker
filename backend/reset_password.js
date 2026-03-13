const crypto = require('crypto');

// Пароль: FitTracker2026
const password = 'FitTracker2026';
const hash = crypto.createHash('sha256').update(password).digest('hex');

console.log('Новый хеш пароля:', hash);
console.log('Обновите users.json с этим хешем');
