from datetime import datetime
from db.database import get_connection
from services.notificacoes import enviar_email, enviar_whatsapp


# ── CRUD de alertas ───────────────────────────────────────────────────────────

def criar_alerta(ticker: str, condicao: str, preco_alvo: float,
                 email: str = "", whatsapp: str = "") -> int:
    """Insere um novo alerta e retorna o ID gerado."""
    conn = get_connection()
    cursor = conn.execute(
        """
        INSERT INTO alertas (ticker, condicao, preco_alvo, email_destino, whatsapp_destino)
        VALUES (?, ?, ?, ?, ?)
        """,
        (ticker.upper(), condicao, preco_alvo, email or None, whatsapp or None),
    )
    conn.commit()
    alerta_id = cursor.lastrowid
    conn.close()
    return alerta_id


def listar_alertas(apenas_ativos: bool = False) -> list[dict]:
    """Retorna todos os alertas (ou só os ativos) como lista de dicts."""
    conn = get_connection()
    query = "SELECT * FROM alertas"
    if apenas_ativos:
        query += " WHERE ativo = 1"
    query += " ORDER BY criado_em DESC"
    rows = conn.execute(query).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def desativar_alerta(alerta_id: int):
    """Marca o alerta como inativo (não deleta para manter histórico)."""
    conn = get_connection()
    conn.execute("UPDATE alertas SET ativo = 0 WHERE id = ?", (alerta_id,))
    conn.commit()
    conn.close()


def deletar_alerta(alerta_id: int):
    """Remove o alerta permanentemente."""
    conn = get_connection()
    conn.execute("DELETE FROM alertas WHERE id = ?", (alerta_id,))
    conn.commit()
    conn.close()


def _marcar_disparado(alerta_id: int):
    conn = get_connection()
    conn.execute(
        "UPDATE alertas SET ativo = 0, disparado_em = datetime('now') WHERE id = ?",
        (alerta_id,),
    )
    conn.commit()
    conn.close()


# ── Verificação de alertas ────────────────────────────────────────────────────

def verificar_alertas(cotacoes_atuais: dict[str, float]) -> list[dict]:
    """
    Verifica os alertas ativos contra as cotações recebidas.

    Parâmetros:
        cotacoes_atuais: dict { "PETR4": 38.50, "VALE3": 67.10, ... }

    Retorna:
        Lista de alertas que foram disparados nesta verificação.
    """
    alertas_ativos = listar_alertas(apenas_ativos=True)
    disparados = []

    for alerta in alertas_ativos:
        ticker = alerta["ticker"]
        preco_atual = cotacoes_atuais.get(ticker)

        if preco_atual is None:
            continue  # Ativo não está na tela atual

        alvo  = alerta["preco_alvo"]
        cond  = alerta["condicao"]
        atingido = (cond == "acima" and preco_atual >= alvo) or \
                   (cond == "abaixo" and preco_atual <= alvo)

        if not atingido:
            continue

        # Dispara notificações
        if alerta.get("email_destino"):
            enviar_email(alerta["email_destino"], ticker, cond, alvo, preco_atual)

        if alerta.get("whatsapp_destino"):
            enviar_whatsapp(alerta["whatsapp_destino"], ticker, cond, alvo, preco_atual)

        _marcar_disparado(alerta["id"])
        disparados.append({**alerta, "preco_atual": preco_atual})

    return disparados
