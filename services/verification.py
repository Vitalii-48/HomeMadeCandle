# services/verification.py
# Уся робота з ключами сесії про підтверджений номер зібрана тут.
# Генерація та верифікація одноразових кодів підтвердження телефону (OTP).
# Код зберігається у Flask-сесії — серверна БД не потрібна.
# Термін дії: 5 хвилин.

import secrets
import time
from flask import session

OTP_TTL = 300       # термін дії коду в секундах (5 хвилин)
OTP_DIGITS = 4  # кількість цифр у коді


def generate_code(phone: str) -> str:
    """
    Зберігає демонстраційний OTP-код та зберігає його у сесії.

    Кожен новий виклик перезаписує попередній код для цього телефону.
    У продакшені код треба надсилати через SMS-сервіс (Twilio, Turbosms тощо).

    Args:
        phone: номер телефону у будь-якому форматі (зберігається як є).

    Returns:
        str: згенерований код (для dev-режиму повертається у відповіді API).
    """
    code = str(secrets.randbelow(9000) + 1000)  # від 1000 до 9999
    session["otp"] = {
        "code": code,
        "phone": phone,
        "expires_at": time.time() + OTP_TTL,
    }
    return code


def check_code(phone: str, code: str) -> bool:
    """
    Перевіряє OTP-код для вказаного телефону.

    Валідація провалюється якщо:
    - OTP відсутній у сесії;
    - телефон не збігається;
    - код прострочений;
    - код невірний.

    У разі успіху — видаляє OTP із сесії (одноразове використання)
    та зберігає верифікований телефон у session["phone_verified"].

    Args:
        phone: номер телефону, що верифікується.
        code: код, введений користувачем.

    Returns:
        bool: True якщо код правильний і актуальний, False — інакше.
    """
    otp = session.get("otp")

    if not otp:
        return False
    if otp["phone"] != phone:
        return False
    if time.time() > otp["expires_at"]:
        session.pop("otp", None)  # очищаємо прострочений код
        return False
    if otp["code"] != code:
        otp["attempts"] = otp.get("attempts", 0) + 1
        if otp["attempts"] >= 5:
            session.pop("otp", None)
        else:
            session["otp"] = otp
        return False

    # Код вірний — очищаємо та фіксуємо верифікований номер
    session.pop("otp", None)
    confirm(phone, by="code")
    return True


def confirm(phone: str, by: str) -> None:
    """Запам'ятовує підтверджений номер. by: "code" або "telegram"."""
    session["phone_verified"] = phone
    session["phone_verified_by"] = by


def is_confirmed(phone: str) -> bool:
    return session.get("phone_verified") == phone


def confirmed_by_telegram() -> bool:
    return session.get("phone_verified_by") == "telegram"


def reset() -> None:
    session.pop("phone_verified", None)
    session.pop("phone_verified_by", None)
