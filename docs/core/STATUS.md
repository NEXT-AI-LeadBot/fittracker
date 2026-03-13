# STATUS — Автоматизация для Сергея

- Проект: ассистент фитнес-тренера Сергея
- Статус: production deployed
- Контур: Telegram-бот + web-панель + PDF/Excel экспорт
- Источник правды: ackend/data.json

## Актуальная продуктовая модель

1. Бот = личный ассистент тренера.
2. Клиенты ботом не пользуются.
3. Основной UX бота: обычная речь и диктовка, а не набор slash-команд.
4. Все данные сохраняются в единую базу проекта.
5. Панель, PDF и Excel читают те же данные.
6. Команды вида pdf Имя Фамилия и эксель Имя Фамилия допустимы как быстрые сервисные шорткаты.
7. AI backend подключается как trainer-specific connector, а не как ядро продукта.

## Что уже есть

- production-домен: https://raaipro.com
- панель: https://raaipro.com/panel
- Telegram-бот: @RA_AI_TRAINER_BOT
- bot service: 
a-trainer-bot.service
- api service: ittracker-api.service
- webhook mode через nginx
- единая база данных и рабочие экспорты PDF / Excel
- серверный каталог ot_ai/ как канонический AI-слой бота

## Что считается правильным целевым поведением

- тренер пишет или диктует свободным языком
- бот распознаёт клиента и тип записи
- бот сохраняет тренировку / замер / питание в систему
- тренер сразу видит это в панели
- тренер может сразу запросить PDF / Excel по клиенту

## Главный незакрытый продуктовый долг

Текущий боевой runtime в src/index.js ещё недостаточно интеллектуальный для продаваемого ассистента.
Правильная цель: переключить production runtime на серверный ot_ai после появления рабочего AI connector.

## Серверный канон

- Сервер — единственное место жизни production-проекта.
- ПК — рабочая копия и резерв.
- src/ сейчас считать legacy-runtime слоем.
- ot_ai/ считать каноническим кандидатом на основной runtime.

## Правило чтения

Если задача не про историю проекта, читать только:
- README.md
- docs/PROJECT_MAP.md
- docs/WORKING_CHECKLIST.md
- docs/PROJECT_SYNC_STATUS.md
- docs/core/STATUS.md
- docs/core/CLEANUP_CHECKLIST.md
- docs/core/LEGACY_RUNTIME_INVENTORY.md
- docs/core/RUNTIME_CLEANUP_POLICY.md
- docs/core/ARCHIVE_POLICY.md
- docs/core/AI_CONNECTOR_MODEL.md
- docs/core/DOCUMENTATION_STANDARD.md
- docs/core/REQUIREMENTS_FROM_CALL.md
- docs/core/MVP_RUNTIME_STATUS.md
- docs/core/BOT_ACCEPTANCE.md
- docs/core/ARCHITECTURE_TARGET.md
