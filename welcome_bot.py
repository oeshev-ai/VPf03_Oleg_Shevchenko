import json
import time
import sys

# Это тот самый итоговый JSON, который выдала модель V2 (с few-shot)
bot_response_json = """
{
  "title": "Онбординг для фрилансеров",
  "steps": [
    "Заполни профиль",
    "Настрой уведомления",
    "Изучи базу знаний",
    "Найди первый заказ",
    "Обратись в чат поддержки"
  ],
  "notes": [
    "Профиль увеличивает шансы на заказы",
    "Уведомления помогут не пропустить важное",
    "База знаний содержит полезные советы"
  ]
}
"""

def type_print(text, delay=0.02):
    """Эффект печатной машинки для красивого вывода в терминале"""
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()

def main():
    # Имитация загрузки
    type_print("🤖 [Система]: Подключение к нейросети...", 0.01)
    time.sleep(0.5)
    
    # Парсим JSON (имитация того, что скрипт получил его от OpenAI)
    try:
        data = json.loads(bot_response_json)
    except json.JSONDecodeError:
        print("❌ Ошибка парсинга JSON")
        return

    print("\n" + "="*50)
    type_print(f"👋 {data['title'].upper()} 👋", 0.03)
    print("="*50 + "\n")

    time.sleep(0.3)

    # Выводим шаги
    print("📋 ВАШ ПЛАН ДЕЙСТВИЙ:")
    for i, step in enumerate(data['steps'], 1):
        type_print(f"  {i}. {step}", 0.02)
        time.sleep(0.2)

    print("\n" + "-"*50 + "\n")
    time.sleep(0.3)

    # Выводим заметки
    print("💡 ВАЖНЫЕ ЗАМЕТКИ:")
    for note in data['notes']:
        type_print(f"  • {note}", 0.02)
        time.sleep(0.2)

    print("\n" + "="*50)
    type_print("Удачной работы на платформе! 🚀", 0.03)

if __name__ == "__main__":
    main()