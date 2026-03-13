"""
Улучшенный парсер сообщений тренера
Двухуровневая архитектура:
  Level 1: Regex + fuzzy match (быстро, дёшево)
  Level 2: LLM (fallback для сложных случаев)
"""
import re
from difflib import SequenceMatcher
from typing import Optional, Dict, Any, List


def fuzzy_match(text: str, candidates: List[str], threshold: float = 0.6) -> Optional[str]:
    """
    Нечёткое совпадение имени клиента.
    
    Args:
        text: Введённое имя (может быть частичное или с опечатками)
        candidates: Список правильных имён из системы
        threshold: Порог сходства (0.6 = 60% совпадения)
    
    Returns:
        Найденное имя или None
    """
    text_lower = text.lower().strip()
    
    # Точное совпадение (быстро)
    for candidate in candidates:
        if text_lower == candidate.lower():
            return candidate
    
    # Fuzzy match (ищем похожие)
    best_match = None
    best_ratio = 0
    
    for candidate in candidates:
        ratio = SequenceMatcher(None, text_lower, candidate.lower()).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best_match = candidate
    
    if best_ratio >= threshold:
        return best_match
    
    return None


def classify_message_type(text: str) -> Optional[str]:
    """
    Классифицировать тип сообщения по ключевым словам (быстро).
    
    Returns:
        "workout" | "measures" | "nutrition" | "report" | "advice" | None
    """
    text_lower = text.lower()
    
    # Тренировка
    workout_keywords = [
        'тренировка', 'трен', 'упражнение', 'упр', 'вес', 'подход',
        'повтор', 'рец', 'сет', 'sets', 'reps', 'weight', 'workout',
        'bench', 'squat', 'deadlift', 'присед', 'жим', 'тяга'
    ]
    if any(kw in text_lower for kw in workout_keywords):
        return 'workout'
    
    # Замеры
    measures_keywords = [
        'замер', 'замеры', 'измер', 'вес', 'см', 'сантиметр',
        'chest', 'waist', 'грудь', 'талия', 'бедра', 'руки',
        'measurements', 'measure', 'кг', 'килограмм'
    ]
    if any(kw in text_lower for kw in measures_keywords):
        return 'measures'
    
    # Питание
    nutrition_keywords = [
        'питание', 'едят', 'ест', 'еда', 'калории', 'ккал',
        'белки', 'жиры', 'углеводы', 'бжу', 'калории',
        'nutrition', 'calories', 'protein', 'fat', 'carbs'
    ]
    if any(kw in text_lower for kw in nutrition_keywords):
        return 'nutrition'
    
    # Отчёт
    report_keywords = ['pdf', 'пдф', 'excel', 'эксель', 'отчет', 'отчёт']
    if any(kw in text_lower for kw in report_keywords):
        return 'report'
    
    # Совет
    advice_keywords = ['совет', 'помоги', 'помощь', 'как', 'что', 'почему']
    if any(kw in text_lower for kw in advice_keywords):
        return 'advice'
    
    return None


def extract_client_and_type(
    text: str,
    clients: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Быстрый парсер: вытащить клиента и тип действия (Level 1).
    
    Args:
        text: Сообщение тренера
        clients: Список клиентов [{id, fname, lname}, ...]
    
    Returns:
        {
            'client_id': 'id или None',
            'client_name': 'найденное имя или то что было в тексте',
            'message_type': 'workout | measures | nutrition | report | advice | unclear',
            'confidence': 'high | low',
            'clarify': 'вопрос для уточнения если нужно'
        }
    """
    result = {
        'client_id': None,
        'client_name': None,
        'message_type': None,
        'confidence': 'high',
        'clarify': None
    }
    
    # Шаг 1: Определить тип
    msg_type = classify_message_type(text)
    result['message_type'] = msg_type or 'unclear'
    
    # Шаг 2: Если это отчёт или совет, может быть просто "pdf Иван"
    pdf_match = re.search(r'(?:pdf|пдф|excel|эксель)\s+([а-яё\w\s]+)', text, re.IGNORECASE)
    if pdf_match:
        client_str = pdf_match.group(1).strip()
        client_name = fuzzy_match(client_str, [f"{c['fname']} {c['lname']}" for c in clients])
        if client_name:
            # Найти ID
            for c in clients:
                if f"{c['fname']} {c['lname']}" == client_name:
                    result['client_id'] = c['id']
                    result['client_name'] = client_name
                    return result
    
    # Шаг 3: Ищем имя в тексте (ФИО)
    # Простой regex: два слова в начале или после ключевых слов
    words = text.split()
    
    # Попробовать найти клиента по фамилии + имя
    for i in range(len(words) - 1):
        candidate = f"{words[i]} {words[i+1]}"
        found = fuzzy_match(candidate, [f"{c['fname']} {c['lname']}" for c in clients])
        if found:
            for c in clients:
                if f"{c['fname']} {c['lname']}" == found:
                    result['client_id'] = c['id']
                    result['client_name'] = found
                    result['confidence'] = 'high'
                    return result
    
    # Шаг 4: Если не нашли, низкая уверенность
    if not result['client_id']:
        result['confidence'] = 'low'
        result['clarify'] = f"Не могу определить клиента. Ваши клиенты: {', '.join(f'{c[\"fname\"]} {c[\"lname\"]}' for c in clients)}"
    
    return result


# Примеры использования
if __name__ == "__main__":
    clients = [
        {'id': '1', 'fname': 'Иван', 'lname': 'Петров'},
        {'id': '2', 'fname': 'Мария', 'lname': 'Сидорова'},
        {'id': '3', 'fname': 'Сергей', 'lname': 'Иванов'},
    ]
    
    # Тест 1: Распознавание клиента
    result = extract_client_and_type("Иван Петров сегодня жим 20кг 10 раз", clients)
    print("Test 1:", result)
    assert result['client_name'] == 'Иван Петров'
    assert result['message_type'] == 'workout'
    
    # Тест 2: Fuzzy match (опечатка)
    result = extract_client_and_type("Иван Петро жим 20кг", clients)
    print("Test 2:", result)
    assert result['client_name'] == 'Иван Петров'
    
    # Тест 3: Неизвестный клиент
    result = extract_client_and_type("Коля Васильев тренировка", clients)
    print("Test 3:", result)
    assert result['client_id'] is None
    assert result['confidence'] == 'low'
    
    print("✅ All tests passed!")
