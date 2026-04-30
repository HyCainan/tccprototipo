import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).parent / "cotacoes.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Cache de cotações da API
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cache_cotacoes (
            ticker          TEXT NOT NULL,
            periodo         TEXT NOT NULL,
            dados_json      TEXT NOT NULL,
            atualizado_em   DATETIME NOT NULL DEFAULT (datetime('now')),
            PRIMARY KEY (ticker, periodo)
        )
    """)

    # Alertas de preço
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alertas (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker              TEXT NOT NULL,
            condicao            TEXT NOT NULL CHECK(condicao IN ('acima', 'abaixo')),
            preco_alvo          REAL NOT NULL,
            email_destino       TEXT,
            whatsapp_destino    TEXT,
            ativo               INTEGER NOT NULL DEFAULT 1,
            criado_em           DATETIME NOT NULL DEFAULT (datetime('now')),
            disparado_em        DATETIME
        )
    """)

    conn.commit()
    conn.close()


# Inicializa automaticamente ao importar
init_db()
