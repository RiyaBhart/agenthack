"""Pytest configuration — conftest for the backend test suite."""

import os

# Set test environment variables before any app imports
os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["ADMIN_USERNAME"] = "testadmin"
os.environ["ADMIN_PASSWORD"] = "testpass"
os.environ["DRY_RUN"] = "true"
os.environ["LOG_LEVEL"] = "WARNING"
