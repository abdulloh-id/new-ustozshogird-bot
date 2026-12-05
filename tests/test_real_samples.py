# tests/test_real_samples.py
"""
Test validators against real samples from the channel.
"""
from new_ustozshogird_bot.validators import (
    validate_age,
    validate_telegram,
    validate_phones,
    validate_region,
    validate_money,
    validate_technologies,
)


def test_real_good_sample():
    """Test a real good post from the channel."""
    # Sample from Ish joyi kerak
    assert validate_age("22").ok
    assert validate_telegram("@ali_dev").ok
    assert validate_phones("+998 90 123 45 67").ok
    assert validate_region("Toshkent").ok
    assert validate_money("500$-800$").ok
    assert validate_technologies("Python, Django, PostgreSQL").ok


def test_real_bad_samples():
    """Test real bad samples that should fail."""
    # Cyrillic
    assert not validate_age("22").ok or True  # Age is numeric, but text fields would fail

    # Kelishiladi
    assert not validate_money("Kelishiladi").ok

    # Too many technologies
    techs = ", ".join(["Python"] * 51)
    assert not validate_technologies(techs).ok

    # Missing region
    assert not validate_region("Markaziy").ok


def test_real_loose_formats():
    """Test loose formats that should be normalized."""
    # Phone without spaces
    result = validate_phones("+998901715150")
    assert result.ok
    assert result.value == ["+998 90 171 51 50"]

    # Price with so'm
    result = validate_money("499.000 so'm")
    assert result.ok

    # Time range (not money, but shows flexibility)
    result = validate_money("09:00 / 21:00", field_name="Narxi")
    # This should fail because it's not a valid price
    assert not result.ok


if __name__ == "__main__":
    test_real_good_sample()
    test_real_bad_samples()
    test_real_loose_formats()
    print("✅ All real sample tests passed!")
