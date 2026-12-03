# AGENTS.md - UstozShogird Bot Project Context

## 1. Project Overview
**UstozShogird Bot** is a Telegram bot for submitting announcements to two channels: `@UstozShogird` (main) and `@UstozShogirdSohalar` (secondary). 
It replaces an older bot by introducing **saved user profiles**, allowing users to post announcements in ~1 minute instead of 5. It features config-driven directions, instant validation, an admin review queue, and an automated publishing scheduler.

## 2. Tech Stack
- **Language:** Python (>=3.11, <3.14)
- **Dependency Management:** Poetry
- **Bot Framework:** aiogram 3 (async)
- **Database:** PostgreSQL (Local dev via DBngin, no Docker)
- **ORM:** SQLAlchemy 2.0 (async) + asyncpg
- **Migrations:** Alembic (async configured)
- **Config:** python-dotenv, PyYAML

## 3. Project Structure
```text
new-ustozshogird-bot/
├── src/
│   ├── main.py                          # Entry point (starts the bot)
│   └── new_ustozshogird_bot/            # Main application package
│       ├── __init__.py
│       ├── models.py                    # SQLAlchemy ORM models (8 tables)
│       ├── config.py                    # (Step 3) Loads YAML and text configs
│       ├── database.py                  # (Step 3) Async DB engine and session
│       └── handlers/                    # (Phase 3) Bot command/FSM handlers
├── alembic/                             # Database migrations
├── config/                              # (Step 3) directions.yaml, remove_words.txt, routing.txt
├── .env                                 # Local secrets (IGNORED by Git)
├── .env.example                         # Template for secrets
├── pyproject.toml                       # Poetry config
└── AGENTS.md                            # THIS FILE
