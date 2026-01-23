# Corossal Labs Website + CRM

Modern marketing site with a WhatsApp lead form and a lightweight CRM dashboard.

## Quick start

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://localhost:8000`.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `WHATSAPP_NUMBER` | WhatsApp number without `+` or spaces. | `15551234567` |
| `ADMIN_USERNAME` | CRM username. | `admin` |
| `ADMIN_PASSWORD` | CRM password (plain text). | `admin123` |
| `ADMIN_PASSWORD_HASH` | Use a hashed password instead of plain text. | _(none)_ |
| `SECRET_KEY` | Flask session secret. | `change-this-secret` |

> Tip: Generate a password hash with:
>
> ```bash
> python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('your-password'))"
> ```

## CRM dashboard

Visit `/crm` to view:

- Visitor tracking (IP, user agent, path).
- Lead submissions.
- Login attempts (success/failure).
