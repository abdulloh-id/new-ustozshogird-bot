# tests/test_validators.py
"""
Test validators against real samples from the channel (good and bad).
"""

import pytest

from new_ustozshogird_bot.validators import (
    validate_age,
    validate_money,
    validate_phones,
    validate_region,
    validate_services,
    validate_technologies,
    validate_telegram,
    validate_text,
)


# ==========================================
# TEXT TESTS
# ==========================================
class TestTextValidator:
    def test_valid_name(self):
        result = validate_text("Ali Valiyev")
        assert result.ok
        assert result.value == "Ali Valiyev"

    def test_cyrillic_rejected(self):
        result = validate_text("Али Валиев")
        assert not result.ok
        assert "lotin alifbosida" in result.error

    def test_emoji_rejected(self):
        result = validate_text("Ali 🎉")
        assert not result.ok
        assert "emoji" in result.error

    def test_link_rejected_when_no_links(self):
        result = validate_text(
            "Mening saytimga tashrif buyuring: example.com", no_links=True
        )
        assert not result.ok
        assert "Havola" in result.error

    def test_link_allowed_when_no_links_false(self):
        result = validate_text("example.com", no_links=False)
        assert result.ok

    def test_max_words(self):
        long_text = " ".join(["so'z"] * 201)
        result = validate_text(long_text, max_words=200)
        assert not result.ok
        assert "200 so'zdan" in result.error

    def test_empty_rejected(self):
        result = validate_text("")
        assert not result.ok

    def test_empty_allowed(self):
        result = validate_text("", allow_empty=True)
        assert result.ok
        assert result.value is None


# ==========================================
# AGE TESTS
# ==========================================
class TestAgeValidator:
    def test_valid_age(self):
        result = validate_age("22")
        assert result.ok
        assert result.value == 22

    def test_age_with_text(self):
        result = validate_age("22 yosh")
        assert result.ok
        assert result.value == 22

    def test_under_16_warning(self):
        result = validate_age("15")
        assert result.ok
        assert "under_16" in result.warnings

    def test_invalid_age(self):
        result = validate_age("yigirma")
        assert not result.ok

    def test_age_out_of_range(self):
        result = validate_age("150")
        assert not result.ok


# ==========================================
# TELEGRAM TESTS
# ==========================================
class TestTelegramValidator:
    def test_valid_username_with_at(self):
        result = validate_telegram("@ali_dev")
        assert result.ok
        assert result.value == "@ali_dev"

    def test_valid_username_without_at(self):
        result = validate_telegram("ali_dev")
        assert result.ok
        assert result.value == "@ali_dev"

    def test_valid_tme_link(self):
        result = validate_telegram("t.me/ali_dev")
        assert result.ok
        assert result.value == "@ali_dev"

    def test_invalid_username(self):
        result = validate_telegram("@")
        assert not result.ok


# ==========================================
# PHONES TESTS
# ==========================================
class TestPhonesValidator:
    def test_single_phone(self):
        result = validate_phones("+998901234567")
        assert result.ok
        assert result.value == ["+998 90 123 45 67"]

    def test_multiple_phones(self):
        result = validate_phones("+998901234567, +998911234567")
        assert result.ok
        assert len(result.value) == 2

    def test_too_many_phones(self):
        phones = ", ".join(["+998901234567"] * 6)
        result = validate_phones(phones)
        assert not result.ok
        assert "5 ta" in result.error

    def test_invalid_phone(self):
        result = validate_phones("123")
        assert not result.ok

    def test_phone_formats(self):
        # 9-digit format
        result = validate_phones("901234567")
        assert result.ok
        assert result.value == ["+998 90 123 45 67"]


# ==========================================
# REGION TESTS
# ==========================================
class TestRegionValidator:
    def test_valid_region(self):
        result = validate_region("Toshkent")
        assert result.ok

    def test_online(self):
        result = validate_region("Online")
        assert result.ok
        assert result.value == "Online"

    def test_missing_region(self):
        result = validate_region("Markaziy")
        assert not result.ok
        assert "Viloyatni" in result.error

    def test_region_with_city(self):
        result = validate_region("Toshkent shahri")
        assert result.ok


# ==========================================
# MONEY TESTS
# ==========================================
class TestMoneyValidator:
    def test_valid_price(self):
        result = validate_money("500$")
        assert result.ok

    def test_valid_range(self):
        result = validate_money("300$-1000$")
        assert result.ok

    def test_valid_with_som(self):
        result = validate_money("500000 so'm")
        assert result.ok

    def test_tekin(self):
        result = validate_money("Tekin", field_name="Narxi")
        assert result.ok
        assert result.value == "Tekin"

    def test_tekin_rejected_for_maosh(self):
        result = validate_money("Tekin", field_name="Maosh")
        assert not result.ok

    def test_amaliyot_uchun(self):
        result = validate_money("Amaliyot uchun", field_name="Maosh")
        assert result.ok
        assert "is_internship" in result.warnings

    def test_kelishiladi_rejected(self):
        result = validate_money("Kelishiladi")
        assert not result.ok
        assert "raqam yoki oraliq" in result.error

    def test_promo_rejected(self):
        result = validate_money("Ikkitasiga bittasi tekin")
        assert not result.ok
        assert "Reklama" in result.error


# ==========================================
# TECHNOLOGIES TESTS
# ==========================================
class TestTechnologiesValidator:
    def test_valid_technologies(self):
        result = validate_technologies("Python, Django, PostgreSQL")
        assert result.ok
        assert result.value == ["Python", "Django", "PostgreSQL"]

    def test_too_many_words(self):
        techs = ", ".join(["Python"] * 51)
        result = validate_technologies(techs)
        assert not result.ok
        assert "50 so'zdan" in result.error

    def test_item_too_long(self):
        result = validate_technologies("A" * 31)
        assert not result.ok
        assert "30 belgidan" in result.error

    def test_item_too_many_words(self):
        result = validate_technologies("Bu juda uzun texnologiya nomi")
        assert not result.ok
        assert "3 so'zdan" in result.error

    def test_punctuation_rejected(self):
        result = validate_technologies("Python.")
        assert not result.ok
        assert "gap belgilari" in result.error


# ==========================================
# SERVICES TESTS
# ==========================================
class TestServicesValidator:
    def test_valid_services(self):
        result = validate_services("SMM, Design, Video montaj")
        assert result.ok
        assert result.value == ["SMM", "Design", "Video montaj"]

    def test_too_many_services(self):
        result = validate_services("SMM, Design, Video, Marketing")
        assert not result.ok
        assert "3 ta" in result.error

    def test_too_many_words(self):
        # 3 services (within limit), but more than 12 words total
        result = validate_services(
            "SMM marketing strategiya reklama, "
            "Design grafika dizayn brending, "
            "Video montaj va reklama yaratish"
        )
        assert not result.ok
        assert "12 so'zdan" in result.error
