"""Локальные настройки. В Docker берём значения из compose.yaml."""

import os

DATABASE = os.getenv("DATABASE_PATH", "todo.db")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

WEBDAV_URL = os.getenv("WEBDAV_URL", "")
WEBDAV_USER = os.getenv("WEBDAV_USER", "")
WEBDAV_PASSWORD = os.getenv("WEBDAV_PASSWORD", "")
