import json
import requests
from datetime import datetime, timedelta
from db.database import get_connection

# Tempo máximo antes de buscar dados frescos da API
CACHE_TTL_MINUTOS = 15


def _cache_valido(ticker: str, periodo: str) -> dict | None:
    """Retorna dados do cache se ainda estiverem dentro do TTL, senão None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT dados_json, atualizado_em FROM cache_cotacoes WHERE ticker = ? AND periodo = ?",
        (ticker, periodo),
    ).fetchone()
    conn.close()

    if row is None:
        return None

    atualizado_em = datetime.fromisoformat(row["atualizado_em"])
    if datetime.utcnow() - atualizado_em < timedelta(minutes=CACHE_TTL_MINUTOS):
        return json.loads(row["dados_json"])

    return None


def _salvar_cache(ticker: str, periodo: str, dados: dict):
    """Insere ou atualiza o cache para ticker+periodo."""
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO cache_cotacoes (ticker, periodo, dados_json, atualizado_em)
        VALUES (?, ?, ?, datetime('now'))
        ON CONFLICT(ticker, periodo) DO UPDATE SET
            dados_json    = excluded.dados_json,
            atualizado_em = excluded.atualizado_em
        """,
        (ticker, periodo, json.dumps(dados)),
    )
    conn.commit()
    conn.close()


def buscar_ativo(ticker: str, periodo: str, token: str) -> dict | None:
    """
    Retorna os dados do ativo.
    Usa cache SQLite se disponível e fresco; caso contrário chama a brapi.dev.
    """
    cached = _cache_valido(ticker, periodo)
    if cached:
        return cached

    url = f"https://brapi.dev/api/quote/{ticker}?range={periodo}&interval=1d&token={token}"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
    except Exception:
        return None

    if "results" in data and data["results"]:
        stock = data["results"][0]
        _salvar_cache(ticker, periodo, stock)
        return stock

    return None


def idade_cache(ticker: str, periodo: str) -> str | None:
    """Retorna string legível com a idade do cache atual, ou None se não existir."""
    conn = get_connection()
    row = conn.execute(
        "SELECT atualizado_em FROM cache_cotacoes WHERE ticker = ? AND periodo = ?",
        (ticker, periodo),
    ).fetchone()
    conn.close()

    if row is None:
        return None

    atualizado_em = datetime.fromisoformat(row["atualizado_em"])
    delta = datetime.utcnow() - atualizado_em
    minutos = int(delta.total_seconds() // 60)
    segundos = int(delta.total_seconds() % 60)

    if minutos == 0:
        return f"{segundos}s atrás"
    return f"{minutos}min {segundos}s atrás"
