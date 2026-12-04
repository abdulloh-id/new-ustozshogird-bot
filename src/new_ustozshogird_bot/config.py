# src/new_ustozshogird_bot/config.py
"""
Config loader: directions.yaml, remove_words.txt, routing.txt.
Validates everything at startup. If broken, raises ConfigError.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


# ==========================================
# ERRORS
# ==========================================
class ConfigError(Exception):
    """Raised when a config file is missing, malformed or invalid."""
    pass


# ==========================================
# DATA CLASSES
# ==========================================
@dataclass
class FieldConfig:
    key: str
    emoji: str
    label: str
    type: str
    required: bool = True
    profile: bool = False
    max_words: int | None = None
    max_items: int | None = None
    one_of: str | None = None
    no_links: bool = False


@dataclass
class DirectionConfig:
    key: str
    title: str
    hashtag: str
    cooldown_days: int = 14
    profile_type: str = "personal"   # "personal" or "company"
    target_channel: str = "UstozShogird"
    name_label: str | None = None
    name_emoji: str | None = None
    fields: list[FieldConfig] = field(default_factory=list)


@dataclass
class RemoveWord:
    pattern: str        # compacted: lowercase, no spaces/hyphens
    original: str
    hint: str | None = None


@dataclass
class RoutingRule:
    kind: str           # "soha", "yosh", "hudud"
    values: list[str]   # compacted values, or ["< 18"] for yosh


@dataclass
class Config:
    directions: dict[str, DirectionConfig]
    remove_words: list[RemoveWord]
    routing_rules: list[RoutingRule]
    channel_links: dict[str, str]
    # Environment-derived settings
    bot_token: str
    admin_ids: list[int]
    channel_main_id: str
    channel_sohalar_id: str
    db_url: str


# ==========================================
# VALID FIELD TYPES
# ==========================================
VALID_FIELD_TYPES = {
    "text", "age", "technologies", "telegram", "phones",
    "region", "money", "services",
}


# ==========================================
# LOADERS
# ==========================================
def _load_env() -> dict[str, str]:
    """Load .env and return required variables, raising ConfigError if missing."""
    load_dotenv()
    required = ["BOT_TOKEN", "ADMIN_IDS", "CHANNEL_MAIN_ID", "CHANNEL_SOHALAR_ID",
                "POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_HOST",
                "POSTGRES_PORT", "POSTGRES_DB"]
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        raise ConfigError(f".env faylda quyidagi o'zgaruvchilar yetishmayapti: {', '.join(missing)}")

    user = os.getenv("POSTGRES_USER")
    pwd = os.getenv("POSTGRES_PASSWORD")
    host = os.getenv("POSTGRES_HOST")
    port = os.getenv("POSTGRES_PORT")
    db = os.getenv("POSTGRES_DB")
    db_url = f"postgresql+asyncpg://{user}:{pwd}@{host}:{port}/{db}"

    admin_ids_raw = os.getenv("ADMIN_IDS", "")
    try:
        admin_ids = [int(x.strip()) for x in admin_ids_raw.split(",") if x.strip()]
    except ValueError:
        raise ConfigError("ADMIN_IDS noto'g'ri formatda. Vergul bilan ajratilgan raqamlar bo'lishi kerak.")

    return {
        "bot_token": os.getenv("BOT_TOKEN"),
        "admin_ids": admin_ids,
        "channel_main_id": os.getenv("CHANNEL_MAIN_ID"),
        "channel_sohalar_id": os.getenv("CHANNEL_SOHALAR_ID"),
        "db_url": db_url,
    }


def _compact(text: str) -> str:
    """Lowercase, remove spaces and hyphens for fuzzy matching."""
    return re.sub(r"[\s\-]+", "", text.lower())


def _load_directions(path: Path) -> dict[str, DirectionConfig]:
    if not path.exists():
        raise ConfigError(f"directions.yaml topilmadi: {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ConfigError(f"directions.yaml noto'g'ri YAML: {e}")

    if not isinstance(data, dict) or "directions" not in data:
        raise ConfigError("directions.yaml da 'directions' bo'limi yo'q.")

    directions: dict[str, DirectionConfig] = {}
    for key, d in data["directions"].items():
        if not isinstance(d, dict):
            raise ConfigError(f"directions.{key} - obyekt emas.")
        for required_key in ("title", "hashtag"):
            if required_key not in d:
                raise ConfigError(f"directions.{key} da '{required_key}' yetishmayapti.")
        if "fields" not in d or not isinstance(d["fields"], list) or len(d["fields"]) == 0:
            raise ConfigError(f"directions.{key} da kamida bitta field bo'lishi kerak.")

        fields: list[FieldConfig] = []
        for i, f in enumerate(d["fields"]):
            if not isinstance(f, dict):
                raise ConfigError(f"directions.{key}.fields[{i}] - obyekt emas.")
            for req in ("key", "emoji", "label", "type"):
                if req not in f:
                    raise ConfigError(f"directions.{key}.fields[{i}] da '{req}' yetishmayapti.")
            if f["type"] not in VALID_FIELD_TYPES:
                raise ConfigError(
                    f"directions.{key}.fields[{i}].type='{f['type']}' noto'g'ri. "
                    f"Ruxsat etilgan: {sorted(VALID_FIELD_TYPES)}"
                )
            fields.append(FieldConfig(
                key=f["key"],
                emoji=f["emoji"],
                label=f["label"],
                type=f["type"],
                required=f.get("required", True),
                profile=f.get("profile", False),
                max_words=f.get("max_words"),
                max_items=f.get("max_items"),
                one_of=f.get("one_of"),
                no_links=f.get("no_links", False),
            ))

        directions[key] = DirectionConfig(
            key=key,
            title=d["title"],
            hashtag=d["hashtag"],
            cooldown_days=d.get("cooldown_days", 14),
            profile_type=d.get("profile_type", "personal"),
            target_channel=d.get("target_channel", "UstozShogird"),
            name_label=d.get("name_label"),
            name_emoji=d.get("name_emoji"),
            fields=fields,
        )

    if not directions:
        raise ConfigError("directions.yaml bo'sh - kamida bitta yo'nalish bo'lishi kerak.")

    return directions


def _load_remove_words(path: Path) -> list[RemoveWord]:
    if not path.exists():
        raise ConfigError(f"remove_words.txt topilmadi: {path}")
    words: list[RemoveWord] = []
    seen_patterns: set[str] = set()
    with path.open("r", encoding="utf-8") as f:
        for line_no, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "=>" in line:
                original, hint = line.split("=>", 1)
                original = original.strip()
                hint = hint.strip()
            else:
                original = line
                hint = None
            if not original:
                raise ConfigError(f"remove_words.txt:{line_no} - bo'sh qator.")
            pattern = _compact(original)
            if pattern in seen_patterns:
                continue  # silently skip duplicates
            seen_patterns.add(pattern)
            words.append(RemoveWord(pattern=pattern, original=original, hint=hint))
    return words


def _load_routing(path: Path) -> list[RoutingRule]:
    if not path.exists():
        raise ConfigError(f"routing.txt topilmadi: {path}")
    rules: list[RoutingRule] = []
    valid_kinds = {"soha", "yosh", "hudud"}
    with path.open("r", encoding="utf-8") as f:
        for line_no, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" not in line:
                raise ConfigError(f"routing.txt:{line_no} - ':' topilmadi. Format: 'shart: qiymat1, qiymat2'")
            kind, _, values_str = line.partition(":")
            kind = kind.strip().lower()
            if kind not in valid_kinds:
                raise ConfigError(
                    f"routing.txt:{line_no} - noma'lum shart '{kind}'. "
                    f"Ruxsat etilgan: {sorted(valid_kinds)}"
                )
            values = [v.strip() for v in values_str.split(",") if v.strip()]
            if not values:
                raise ConfigError(f"routing.txt:{line_no} - qiymatlar bo'sh.")
            rules.append(RoutingRule(kind=kind, values=values))
    return rules


# ==========================================
# MAIN LOADER
# ==========================================
def _find_config_dir() -> Path:
    """Find the config/ folder. Works whether run from project root or elsewhere."""
    # When running `poetry run python src/main.py`, cwd is project root.
    candidate = Path.cwd() / "config"
    if candidate.is_dir():
        return candidate
    # Fallback: relative to this file (src/new_ustozshogird_bot/config.py -> ../../config)
    candidate = Path(__file__).resolve().parents[2] / "config"
    if candidate.is_dir():
        return candidate
    raise ConfigError("config/ papkasi topilmadi. Loyiha ildizida config/ papkasi bo'lishi kerak.")


def load_config() -> Config:
    """Load and validate all config files. Raises ConfigError on any problem."""
    config_dir = _find_config_dir()

    env = _load_env()
    directions = _load_directions(config_dir / "directions.yaml")
    remove_words = _load_remove_words(config_dir / "remove_words.txt")
    routing_rules = _load_routing(config_dir / "routing.txt")

    # Load channel_links from directions.yaml
    with (config_dir / "directions.yaml").open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    channel_links = raw.get("channel_links", {})
    if not channel_links:
        raise ConfigError("directions.yaml da 'channel_links' bo'limi yetishmayapti.")

    return Config(
        directions=directions,
        remove_words=remove_words,
        routing_rules=routing_rules,
        channel_links=channel_links,
        bot_token=env["bot_token"],
        admin_ids=env["admin_ids"],
        channel_main_id=env["channel_main_id"],
        channel_sohalar_id=env["channel_sohalar_id"],
        db_url=env["db_url"],
    )


# ==========================================
# SINGLETON
# ==========================================
_config: Config | None = None


def get_config() -> Config:
    """Return the loaded config, loading it on first call."""
    global _config
    if _config is None:
        _config = load_config()
    return _config


def reload_config() -> Config:
    """Force-reload all config files. Raises ConfigError if broken."""
    global _config
    _config = load_config()
    return _config
