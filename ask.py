#!/usr/bin/env python3
"""Текстовый интерфейс: выбор промпта → запрос к модели → сохранение ответа."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
import os

ROOT = Path(__file__).resolve().parent
PROMPTS_FILE = ROOT / "prompts.json"
ANSWERS_FILE = ROOT / "answers.json"
ENV_FILE = ROOT / ".env"


def load_config() -> dict:
    load_dotenv(ENV_FILE)
    api_key = os.getenv("AITUNNEL_API_KEY", "").strip()
    base_url = os.getenv("AITUNNEL_BASE_URL", "").strip()
    model = os.getenv("DEFAULT_MODEL", "gpt-4o-mini").strip()
    temperature = float(os.getenv("DEFAULT_TEMPERATURE", "0.2"))
    max_tokens = int(os.getenv("DEFAULT_MAX_TOKENS", "1024"))
    system_prompt = os.getenv("SYSTEM_PROMPT", "").strip()

    missing = [name for name, value in [
        ("AITUNNEL_API_KEY", api_key),
        ("AITUNNEL_BASE_URL", base_url),
    ] if not value]
    if missing:
        raise SystemExit(f"В .env не заданы: {', '.join(missing)}")

    return {
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "system_prompt": system_prompt,
    }


def load_prompts() -> list[dict]:
    if not PROMPTS_FILE.exists():
        raise SystemExit(f"Файл не найден: {PROMPTS_FILE}")
    data = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    prompts = data.get("prompts", [])
    if not prompts:
        raise SystemExit("В prompts.json нет промптов.")
    return prompts


def load_answers() -> list[dict]:
    if not ANSWERS_FILE.exists():
        return []
    try:
        data = json.loads(ANSWERS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("answers"), list):
        return data["answers"]
    return []


def save_answers(answers: list[dict]) -> None:
    ANSWERS_FILE.write_text(
        json.dumps({"answers": answers}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def build_system_instructions(config: dict, prompt: dict) -> str:
    parts = []
    if config["system_prompt"]:
        parts.append(config["system_prompt"])
    role = (prompt.get("role") or "").strip()
    if role:
        parts.append(role)
    return "\n\n".join(parts)


def build_user_message(prompt: dict) -> str:
    sections = []
    for key, title in [
        ("context", "Контекст"),
        ("question", "Вопрос"),
        ("format", "Формат ответа"),
        ("test_input", "Входные данные"),
    ]:
        value = (prompt.get(key) or "").strip()
        if value:
            sections.append(f"{title}:\n{value}")
    return "\n\n".join(sections)


def print_header() -> None:
    print()
    print("=" * 60)
    print("  Запрос к модели по промпту из prompts.json")
    print("=" * 60)


def print_prompts(prompts: list[dict]) -> None:
    print("\nДоступные промпты:\n")
    for p in prompts:
        print(f"  [{p['id']}] {p.get('name', 'без имени')}")
    print()


def print_config(config: dict) -> None:
    print("Параметры из .env:")
    print(f"  модель:        {config['model']}")
    print(f"  temperature:   {config['temperature']}")
    print(f"  max_tokens:    {config['max_tokens']}")
    system = config["system_prompt"] or "(пусто)"
    preview = system if len(system) <= 80 else system[:77] + "..."
    print(f"  system:        {preview}")
    print()


def ask_prompt_id(prompts: list[dict]) -> dict | None:
    ids = {int(p["id"]): p for p in prompts}
    while True:
        raw = input("Введите id промпта (или q — выход): ").strip()
        if raw.lower() in {"q", "quit", "exit", "выход"}:
            return None
        if not raw.isdigit():
            print("  Нужно целое число id.\n")
            continue
        prompt_id = int(raw)
        if prompt_id not in ids:
            print(f"  Промпт с id={prompt_id} не найден. Доступны: {', '.join(map(str, sorted(ids)))}\n")
            continue
        return ids[prompt_id]


def ask_model(client: OpenAI, config: dict, system: str, user: str) -> str:
    response = client.chat.completions.create(
        model=config["model"],
        temperature=config["temperature"],
        max_tokens=config["max_tokens"],
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    content = response.choices[0].message.content
    return content or ""


def main() -> int:
    print_header()
    config = load_config()
    prompts = load_prompts()
    print_config(config)
    print_prompts(prompts)

    client = OpenAI(api_key=config["api_key"], base_url=config["base_url"])

    while True:
        prompt = ask_prompt_id(prompts)
        if prompt is None:
            print("Выход.")
            return 0

        system = build_system_instructions(config, prompt)
        user = build_user_message(prompt)

        print("-" * 60)
        print(f"Промпт: [{prompt['id']}] {prompt.get('name', '')}")
        print(f"Модель: {config['model']} | temperature={config['temperature']}")
        print("-" * 60)
        print("Отправка запроса...\n")

        try:
            answer_text = ask_model(client, config, system, user)
        except Exception as exc:
            print(f"Ошибка запроса к API: {exc}\n", file=sys.stderr)
            continue

        print("Ответ модели:")
        print("-" * 60)
        print(answer_text)
        print("-" * 60)

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prompt_id": prompt["id"],
            "prompt_name": prompt.get("name"),
            "model": config["model"],
            "temperature": config["temperature"],
            "system_instructions": system,
            "answer": answer_text,
        }

        answers = load_answers()
        answers.append(record)
        save_answers(answers)

        print(f"\nСохранено в {ANSWERS_FILE.name} (всего записей: {len(answers)})")
        print_prompts(prompts)


if __name__ == "__main__":
    raise SystemExit(main())
