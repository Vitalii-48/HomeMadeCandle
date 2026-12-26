import secrets
import time
from flask import session

OTP_TTL = 300
OTP_DIGITS = 4


def generate_code(phone: str) -> str:
    """Demo only: no SMS is sent, the code is shown to the visitor."""
    code = str(secrets.randbelow(9000) + 1000)
    session["otp"] = {
        "code": code,
        "phone": phone,
        "expires_at": time.time() + OTP_TTL,
    }
    return code


def check_code(phone: str, code: str) -> bool:
    otp = session.get("otp")

    if not otp:
        return False
    if otp["phone"] != phone:
        return False
    if time.time() > otp["expires_at"]:
        session.pop("otp", None)
        return False
    if otp["code"] != code:
        otp["attempts"] = otp.get("attempts", 0) + 1
        if otp["attempts"] >= 5:
            session.pop("otp", None)
        else:
            session["otp"] = otp
        return False

    session.pop("otp", None)
    confirm(phone, by="code")
    return True


def confirm(phone: str, by: str) -> None:
    session["phone_verified"] = phone
    session["phone_verified_by"] = by


def is_confirmed(phone: str) -> bool:
    return session.get("phone_verified") == phone


def confirmed_by_telegram() -> bool:
    return session.get("phone_verified_by") == "telegram"


def reset() -> None:
    session.pop("phone_verified", None)
    session.pop("phone_verified_by", None)
