# src/new_ustozshogird_bot/validators.py
"""
Pure validator functions for each field type.
No Telegram, no database — just input in, result out.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


# ==========================================
# RESULT TYPE
# ==========================================
@dataclass
class ValidationResult:
    ok: bool
    value: Any = None           # normalized value if ok
    error: str | None = None    # error message if not ok
    warnings: list[str] = field(default_factory=list)  # non-blocking warnings

    @classmethod
    def success(cls, value: Any, warnings: list[str] | None = None) -> "ValidationResult":
        return cls(ok=True, value=value, warnings=warnings or [])

    @classmethod
    def failure(cls, error: str) -> "ValidationResult":
        return cls(ok=False, error=error)


# ==========================================
# UZBEKISTAN REGIONS
# ==========================================
UZBEK_REGIONS = [
    "andijon", "buxoro", "fargona", "farg'ona", "jizzax", "xorazm",
    "namangan", "navoiy", "qashqadaryo", "qarshi", "samarqand", "sirdaryo",
    "guliston", "surxondaryo", "termiz", "toshkent", "chirchiq", "olmaliq",
    "angren", "bekobod", "nurafshon", "qoraqalpogiston", "nukus", "urganch",
]


# ==========================================
# HELPERS
# ==========================================
def _has_cyrillic(text: str) -> bool:
    """Check if text contains any Cyrillic character."""
    return bool(re.search(r"[\u0400-\u04FF]", text))


def _has_emoji(text: str) -> bool:
    """Check if text contains any emoji."""
    # Common emoji ranges
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map
        "\U0001F1E0-\U0001F1FF"  # flags
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "\U0001f926-\U0001f937"
        "\U00010000-\U0010ffff"
        "]+",
        flags=re.UNICODE
    )
    return bool(emoji_pattern.search(text))


def _has_link(text: str) -> bool:
    """Check if text contains a URL or link."""
    link_pattern = re.compile(
        r"(https?://|www\.|t\.me/|@\w+|\.\w{2,4}(?:/|\s|$))",
        re.IGNORECASE
    )
    # Exclude Telegram @usernames from link detection for telegram field
    # But for general text, @username is a link
    return bool(link_pattern.search(text))


def _has_link_general(text: str) -> bool:
    """Check for URLs (http, www, .uz, .com, etc.) but NOT @usernames."""
    link_pattern = re.compile(
        r"(https?://|www\.|\.\w{2,4}(?:/|\s|$))",
        re.IGNORECASE
    )
    return bool(link_pattern.search(text))


# ==========================================
# TEXT VALIDATOR (generic)
# ==========================================
def validate_text(
    value: str,
    *,
    max_words: int | None = None,
    no_links: bool = False,
    allow_empty: bool = False,
) -> ValidationResult:
    """Validate generic text field (name, occupation, goal, extra, etc.)."""
    text = value.strip()

    if not text:
        if allow_empty:
            return ValidationResult.success(None)
        return ValidationResult.failure("Bo'sh qiymat qabul qilinmaydi.")

    # Latin-only check
    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    # No emoji check
    if _has_emoji(text):
        return ValidationResult.failure("Matn ichida stiker yoki emoji bo'lmasligi kerak.")

    # No links check
    if no_links and _has_link_general(text):
        return ValidationResult.failure("Havola va reklama yozish mumkin emas.")

    # Word count check
    if max_words is not None:
        word_count = len(text.split())
        if word_count > max_words:
            return ValidationResult.failure(
                f"Matn {max_words} so'zdan oshmasligi kerak. Hozir: {word_count} so'z."
            )

    return ValidationResult.success(text)


# ==========================================
# AGE VALIDATOR
# ==========================================
def validate_age(value: str) -> ValidationResult:
    """Validate age field. Any age accepted, under 16 flagged as warning."""
    text = value.strip()

    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    # Extract number
    match = re.search(r"\d+", text)
    if not match:
        return ValidationResult.failure("Yoshni raqam bilan yozing (masalan: 22).")

    try:
        age = int(match.group())
    except ValueError:
        return ValidationResult.failure("Yoshni raqam bilan yozing (masalan: 22).")

    if age < 1 or age > 120:
        return ValidationResult.failure("Noto'g'ri yosh. 1 dan 120 gacha bo'lishi kerak.")

    warnings = []
    if age < 16:
        warnings.append("under_16")  # Admin will see this

    return ValidationResult.success(age, warnings=warnings)


# ==========================================
# TELEGRAM VALIDATOR
# ==========================================
def validate_telegram(value: str) -> ValidationResult:
    """Validate Telegram username or link."""
    text = value.strip()

    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    # Accept @username
    if text.startswith("@"):
        username = text[1:]
        if re.match(r"^[a-zA-Z0-9_]{3,32}$", username):
            return ValidationResult.success(f"@{username}")
        return ValidationResult.failure("Noto'g'ri Telegram username.")

    # Accept t.me/username
    if "t.me/" in text:
        match = re.search(r"t\.me/([a-zA-Z0-9_]{3,32})", text)
        if match:
            return ValidationResult.success(f"@{match.group(1)}")
        return ValidationResult.failure("Noto'g'ri Telegram havola.")

    # Accept plain username (without @)
    if re.match(r"^[a-zA-Z0-9_]{3,32}$", text):
        return ValidationResult.success(f"@{text}")

    return ValidationResult.failure(
        "Telegram username yozing (masalan: @ali_dev yoki ali_dev)."
    )


# ==========================================
# PHONES VALIDATOR
# ==========================================
def validate_phones(value: str, max_items: int = 5) -> ValidationResult:
    """Validate 1 to 5 phone numbers. Normalize to +998 XX XXX XX XX format."""
    text = value.strip()

    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    # Split by comma, semicolon, newline, or multiple spaces
    parts = re.split(r"[,;\n]+|\s{2,}", text)
    phones = [p.strip() for p in parts if p.strip()]

    if not phones:
        return ValidationResult.failure("Telefon raqamini yozing.")

    if len(phones) > max_items:
        return ValidationResult.failure(
            f"Ko'pi bilan {max_items} ta telefon raqami yozish mumkin. Hozir: {len(phones)} ta."
        )

    normalized = []
    for phone in phones:
        # Remove all non-digit characters
        digits = re.sub(r"[^\d]", "", phone)

        # Handle different formats
        if digits.startswith("998") and len(digits) == 12:
            # +998XXXXXXXXX
            normalized.append(f"+998 {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:12]}")
        elif digits.startswith("8") and len(digits) == 12:
            # 8998XXXXXXX -> +998
            normalized.append(f"+998 {digits[4:6]} {digits[6:9]} {digits[9:11]} {digits[11:13]}")
        elif len(digits) == 9:
            # 901234567 -> +998 90 123 45 67
            normalized.append(f"+998 {digits[0:2]} {digits[2:5]} {digits[5:7]} {digits[7:9]}")
        else:
            return ValidationResult.failure(
                f"Noto'g'ri telefon raqami: {phone}. "
                "Masalan: +998 90 123 45 67 yoki 90 123 45 67."
            )

    return ValidationResult.success(normalized)


# ==========================================
# REGION VALIDATOR
# ==========================================
def validate_region(value: str) -> ValidationResult:
    """Validate region. Must contain viloyat/country, except 'Online'."""
    text = value.strip()

    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    if not text:
        return ValidationResult.failure("Hududni yozing.")

    # Special case: Online
    if text.lower() == "online":
        return ValidationResult.success("Online")

    # Check if text contains a known Uzbek region
    text_lower = text.lower()
    has_region = any(region in text_lower for region in UZBEK_REGIONS)

    if not has_region:
        return ValidationResult.failure(
            "Viloyatni ham yozing (masalan: Toshkent, Samarqand, Farg'ona). "
            "Agar chet elda bo'lsangiz, davlatni yozing."
        )

    return ValidationResult.success(text)


# ==========================================
# MONEY VALIDATOR
# ==========================================
def validate_money(
    value: str,
    *,
    field_name: str = "Narxi",  # "Narxi" or "Maosh"
    is_job_seeker: bool = False,  # For "Amaliyot uchun" in Narxi
) -> ValidationResult:
    """Validate price/salary field."""
    text = value.strip()

    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    if not text:
        return ValidationResult.failure(f"{field_name}ni yozing.")

    # Special allowed words
    if text.lower() == "tekin":
        if field_name == "Maosh":
            return ValidationResult.failure("'Tekin' faqat Narxi uchun ruxsat etilgan.")
        return ValidationResult.success("Tekin")

    if text.lower() in ["amaliyot uchun", "amaliyot"]:
        if field_name == "Narxi" and not is_job_seeker:
            return ValidationResult.failure(
                "'Amaliyot uchun' faqat Maosh yoki ish izlovchining Narxi uchun ruxsat etilgan."
            )
        return ValidationResult.success("Amaliyot uchun", warnings=["is_internship"])

    # Reject "Kelishiladi"
    if text.lower() == "kelishiladi":
        return ValidationResult.failure(
            "Narxni raqam yoki oraliq ko'rinishida yozing, masalan: 300$-1000$."
        )

    # Check for promo text (very basic)
    if re.search(r"(ikkitasiga|bittasi|aksiya|chegirma)", text, re.IGNORECASE):
        return ValidationResult.failure("Reklama matni yozish mumkin emas.")

    # Accept number or range: 500$, 500-1000$, 500000 so'm, 25$ dan boshlab
    # Pattern: number(s) with optional currency and range
    pattern = r"^[\d\s.,]+(?:\$|so'm|usd)?(?:\s*-\s*[\d\s.,]+(?:\$|so'm|usd)?)?(?:\s+dan\s+boshlab)?$"
    if not re.match(pattern, text, re.IGNORECASE):
        return ValidationResult.failure(
            "Narxni raqam yoki oraliq ko'rinishida yozing, masalan: 300$-1000$ yoki 500000 so'm."
        )

    # Must contain at least one digit
    if not re.search(r"\d", text):
        return ValidationResult.failure(
            "Narxni raqam yoki oraliq ko'rinishida yozing, masalan: 300$-1000$."
        )

    return ValidationResult.success(text)


# ==========================================
# TECHNOLOGIES VALIDATOR
# ==========================================
def validate_technologies(value: str, max_words: int = 50) -> ValidationResult:
    """Validate technologies field. Max 50 words total, per-item limits."""
    text = value.strip()

    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    if not text:
        return ValidationResult.failure("Texnologiyalarni yozing.")

    # Split by comma, semicolon, newline
    items = re.split(r"[,;\n]+", text)
    items = [item.strip() for item in items if item.strip()]

    if not items:
        return ValidationResult.failure("Texnologiyalarni yozing.")

    # Check total word count
    total_words = sum(len(item.split()) for item in items)
    if total_words > max_words:
        return ValidationResult.failure(
            f"Texnologiyalar {max_words} so'zdan oshmasligi kerak. "
            f"Ro'yxatni qisqartirib, qayta yuboring. Hozir: {total_words} so'z."
        )

    # Check per-item limits
    for item in items:
        words = item.split()
        if len(words) > 3:
            return ValidationResult.failure(
                f"Har bir texnologiya 3 so'zdan oshmasligi kerak. "
                f"'{item}' da {len(words)} so'z bor."
            )
        if len(item) > 30:
            return ValidationResult.failure(
                f"Har bir texnologiya 30 belgidan oshmasligi kerak. "
                f"'{item}' da {len(item)} belgi bor."
            )
        # No sentence punctuation
        if re.search(r"[.!?]", item):
            return ValidationResult.failure(
                f"Texnologiya nomida gap belgilari bo'lmasligi kerak: '{item}'."
            )

    return ValidationResult.success(items)


# ==========================================
# SERVICES VALIDATOR (Xizmatlar)
# ==========================================
def validate_services(value: str, max_items: int = 3, max_words: int = 12) -> ValidationResult:
    """Validate services field. Max 3 services, max 12 words total."""
    text = value.strip()

    if _has_cyrillic(text):
        return ValidationResult.failure("Iltimos, lotin alifbosida yozing.")

    if not text:
        return ValidationResult.failure("Xizmatlarni yozing.")

    # Split by comma, semicolon, newline
    items = re.split(r"[,;\n]+", text)
    items = [item.strip() for item in items if item.strip()]

    if not items:
        return ValidationResult.failure("Xizmatlarni yozing.")

    if len(items) > max_items:
        return ValidationResult.failure(
            f"Ko'pi bilan {max_items} ta xizmat yozish mumkin. Hozir: {len(items)} ta."
        )

    total_words = sum(len(item.split()) for item in items)
    if total_words > max_words:
        return ValidationResult.failure(
            f"Xizmatlar {max_words} so'zdan oshmasligi kerak. Hozir: {total_words} so'z."
        )

    return ValidationResult.success(items)


# ==========================================
# DISPATCHER
# ==========================================
def validate_field(field_type: str, value: str, **kwargs) -> ValidationResult:
    """Dispatch to the right validator based on field type."""
    validators = {
        "text": validate_text,
        "age": validate_age,
        "telegram": validate_telegram,
        "phones": validate_phones,
        "region": validate_region,
        "money": validate_money,
        "technologies": validate_technologies,
        "services": validate_services,
    }

    validator = validators.get(field_type)
    if not validator:
        return ValidationResult.failure(f"Noma'lum maydon turi: {field_type}")

    return validator(value, **kwargs)
