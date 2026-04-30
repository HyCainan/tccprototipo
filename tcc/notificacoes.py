import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

# ── E-mail (SMTP) ─────────────────────────────────────────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", 587))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

# ── Twilio WhatsApp ───────────────────────────────────────────────────────────
TWILIO_ACCOUNT_SID  = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN   = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_WHATSAPP = os.getenv("TWILIO_FROM_WHATSAPP", "whatsapp:+14155238886")  # sandbox Twilio


def enviar_email(destinatario: str, ticker: str, condicao: str, preco_alvo: float, preco_atual: float) -> bool:
    """Envia e-mail de alerta via SMTP."""
    if not SMTP_USER or not SMTP_PASSWORD:
        print("[Email] Credenciais SMTP não configuradas.")
        return False

    sinal = "⬆️ subiu acima de" if condicao == "acima" else "⬇️ caiu abaixo de"

    assunto = f"🔔 Alerta B3 — {ticker} {sinal} R$ {preco_alvo:.2f}"
    corpo_html = f"""
    <html><body>
    <h2 style="color:#1a1a2e;">🔔 Alerta de Preço B3</h2>
    <p>Seu alerta para <strong>{ticker}</strong> foi disparado:</p>
    <table style="border-collapse:collapse;">
        <tr><td style="padding:6px 12px;"><strong>Ativo</strong></td><td>{ticker}</td></tr>
        <tr><td style="padding:6px 12px;"><strong>Condição</strong></td><td>{sinal} R$ {preco_alvo:.2f}</td></tr>
        <tr><td style="padding:6px 12px;"><strong>Preço atual</strong></td><td><strong>R$ {preco_atual:.2f}</strong></td></tr>
    </table>
    <br>
    <p style="color:#888;font-size:12px;">Enviado pelo app Cotações B3</p>
    </body></html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = assunto
    msg["From"]    = SMTP_USER
    msg["To"]      = destinatario
    msg.attach(MIMEText(corpo_html, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, destinatario, msg.as_string())
        return True
    except Exception as e:
        print(f"[Email] Erro ao enviar: {e}")
        return False


def enviar_whatsapp(destinatario: str, ticker: str, condicao: str, preco_alvo: float, preco_atual: float) -> bool:
    """Envia mensagem WhatsApp via Twilio Sandbox."""
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        print("[WhatsApp] Credenciais Twilio não configuradas.")
        return False

    try:
        from twilio.rest import Client
    except ImportError:
        print("[WhatsApp] Pacote twilio não instalado. Execute: pip install twilio")
        return False

    sinal = "subiu acima de" if condicao == "acima" else "caiu abaixo de"
    mensagem = (
        f"🔔 *Alerta B3 — {ticker}*\n\n"
        f"O ativo *{ticker}* {sinal} R$ {preco_alvo:.2f}.\n"
        f"💰 Preço atual: *R$ {preco_atual:.2f}*\n\n"
        f"_Enviado pelo app Cotações B3_"
    )

    # Garante o prefixo correto
    to_whatsapp = destinatario if destinatario.startswith("whatsapp:") else f"whatsapp:{destinatario}"

    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=mensagem,
            from_=TWILIO_FROM_WHATSAPP,
            to=to_whatsapp,
        )
        return True
    except Exception as e:
        print(f"[WhatsApp] Erro ao enviar: {e}")
        return False
