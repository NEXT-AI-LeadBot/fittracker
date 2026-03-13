"""
Форматирование превью данных для подтверждения тренером
"""


def format_measures_confirm(data: dict, client_name: str) -> str:
    lines = [f"📏 *Замеры — {client_name}*", f"📅 {data.get('date', '—')}"]
    if data.get("weight"):  lines.append(f"⚖️ Вес: *{data['weight']} кг*")
    if data.get("fat"):     lines.append(f"💧 % жира: {data['fat']}%")
    if data.get("chest"):   lines.append(f"👕 Грудь: {data['chest']} см")
    if data.get("waist"):   lines.append(f"📐 Талия: *{data['waist']} см*")
    if data.get("hips"):    lines.append(f"🔵 Бёдра: {data['hips']} см")
    if data.get("armR") or data.get("armL"):
        lines.append(f"💪 Плечо П/Л: {data.get('armR','—')}/{data.get('armL','—')} см")
    if data.get("thighR") or data.get("thighL"):
        lines.append(f"🦵 Бедро П/Л: {data.get('thighR','—')}/{data.get('thighL','—')} см")
    if data.get("calf"):    lines.append(f"🦶 Голень: {data['calf']} см")
    if data.get("notes"):   lines.append(f"📝 {data['notes']}")
    return "\n".join(lines)


def format_workout_confirm(data: dict, client_name: str) -> str:
    lines = [
        f"🏋️ *Тренировка — {client_name}*",
        f"📅 {data.get('date', '—')} | {data.get('type', '—')}",
    ]
    if data.get("duration"): lines.append(f"⏱ {data['duration']} мин")
    if data.get("hr"):        lines.append(f"❤️ Пульс: {data['hr']}")
    if data.get("feel"):      lines.append(f"😊 {data['feel']}")

    exs = data.get("exercises", [])
    if exs:
        lines.append("\n*Упражнения:*")
        for e in exs:
            delta = ""
            if e.get("weight") and e.get("prevWeight"):
                d = round(float(e["weight"]) - float(e["prevWeight"]), 1)
                delta = f" (пред: {e['prevWeight']}кг, {'📈+' if d > 0 else '📉'}{d}кг)"
            lines.append(
                f"• {e['name']} — {e.get('sets','?')}×{e.get('reps','?')} × *{e.get('weight','?')} кг*{delta}"
            )
    if data.get("notes"):
        lines.append(f"\n📝 {data['notes']}")
    return "\n".join(lines)


def format_nutrition_confirm(data: dict, client_name: str) -> str:
    lines = [f"🥗 *Питание — {client_name}*", f"📅 {data.get('date', '—')}"]
    if data.get("calFact"):    lines.append(f"🔥 Калории факт: *{data['calFact']} ккал*")
    if data.get("calNorm"):    lines.append(f"📊 Норма: {data['calNorm']} ккал")
    if data.get("prot"):       lines.append(f"🥩 Белки: {data['prot']} г")
    if data.get("fat"):        lines.append(f"🧈 Жиры: {data['fat']} г")
    if data.get("carb"):       lines.append(f"🍞 Углеводы: {data['carb']} г")
    if data.get("water"):      lines.append(f"💧 Вода: {data['water']} мл")
    if data.get("correction"): lines.append(f"\n✏️ Коррекция: *{data['correction']}*")
    if data.get("reason"):     lines.append(f"💡 Причина: {data['reason']}")
    return "\n".join(lines)
