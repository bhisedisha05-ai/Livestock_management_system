import smtplib
from email.message import EmailMessage

from app.settings import Settings


def build_password_reset_link(token: str, *, base_url: str | None = None) -> str:
    settings = Settings()
    url = base_url or getattr(settings, "FRONTEND_RESET_URL", "http://localhost:3000/reset-password")
    if "?token=" in url:
        return f"{url}&token={token}"
    return f"{url.rstrip('/')}?token={token}"


def send_password_reset_email(to_email: str, token: str, expires_in_minutes: int = 30) -> None:
    settings = Settings()
    smtp_host = getattr(settings, "SMTP_HOST", None)
    smtp_port = getattr(settings, "SMTP_PORT", None)
    smtp_username = getattr(settings, "SMTP_USERNAME", None)
    smtp_password = getattr(settings, "SMTP_PASSWORD", None)
    from_email = getattr(settings, "SMTP_FROM_EMAIL", None)

    if not all([smtp_host, smtp_port, smtp_username, smtp_password, from_email]):
        raise RuntimeError(
            "SMTP settings are not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USERNAME, "
            "SMTP_PASSWORD, SMTP_FROM_EMAIL, and FRONTEND_RESET_URL in the environment."
        )

    reset_link = build_password_reset_link(token, base_url=getattr(settings, "FRONTEND_RESET_URL", None))
    subject = "Reset your password"
    body = (
        "You requested a password reset.\n\n"
        f"Use the following link to reset your password: {reset_link}\n\n"
        f"This link expires in {expires_in_minutes} minutes.\n\n"
        "If you did not request this, you can ignore this email."
    )

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = from_email
    message["To"] = to_email
    message.set_content(body)

    with smtplib.SMTP(smtp_host, int(smtp_port)) as server:
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.send_message(message)
