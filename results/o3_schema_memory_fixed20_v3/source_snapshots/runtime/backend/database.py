"""Shared PostgreSQL connection, independent of Schema Memory and audit features."""
import psycopg
from psycopg.rows import dict_row
from pneuma_seeker.shared.config import Config


def connect():
    config = Config()
    return psycopg.connect(
        host=config.POSTGRES_HOST, port=config.POSTGRES_PORT,
        dbname=config.POSTGRES_DB, user=config.POSTGRES_USER,
        password=config.POSTGRES_PASSWORD, connect_timeout=15,
        row_factory=dict_row,
    )
