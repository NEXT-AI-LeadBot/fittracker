#!/bin/bash
# Установка systemd service для FitTracker бота
# Запустить с sudo: sudo bash SYSTEMD_SETUP.sh

set -e

echo "🚀 Настройка systemd service для RA_AI Trainer Bot..."

# 1. Копировать unit file
echo "📋 Копирую service file..."
cat > /etc/systemd/system/ra-trainer-bot.service << 'EOF'
[Unit]
Description=RA_AI Trainer Bot (FitTracker)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/.openclaw/workspace/projects/автоматизация-для-сергея/bot_ai
ExecStart=/usr/bin/python3 main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Security
NoNewPrivileges=true
PrivateTmp=true

# Resource limits
MemoryLimit=512M
CPUQuota=50%

[Install]
WantedBy=multi-user.target
EOF

# 2. Перезагрузить daemon
echo "🔄 Перезагружаю systemd daemon..."
systemctl daemon-reload

# 3. Включить автозагрузку
echo "✅ Включаю auto-start при загрузке системы..."
systemctl enable ra-trainer-bot.service

# 4. Запустить сервис
echo "🚀 Запускаю service..."
systemctl start ra-trainer-bot.service

# 5. Проверить статус
echo ""
echo "📊 Статус service:"
systemctl status ra-trainer-bot.service --no-pager

# 6. Показать логи
echo ""
echo "📝 Последние логи (последние 20 строк):"
journalctl -u ra-trainer-bot.service -n 20 --no-pager

echo ""
echo "✅ Установка завершена!"
echo ""
echo "Полезные команды:"
echo "  systemctl status ra-trainer-bot.service        # Проверить статус"
echo "  systemctl restart ra-trainer-bot.service       # Перезагрузить"
echo "  systemctl stop ra-trainer-bot.service          # Остановить"
echo "  journalctl -u ra-trainer-bot.service -f        # Смотреть логи (follow)"
echo "  systemctl disable ra-trainer-bot.service       # Отключить auto-start"
