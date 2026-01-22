# MiniShop — E‑commerce Flask (ready for production deploy)

Questo progetto è un mini e‑commerce completo in Flask, con:
- Catalogo prodotti + pagina dettaglio prodotto
- Carrello guest (session) e carrello utente (DB)
- Ordini + decremento stock
- Admin per gestione prodotti/stock
- Sicurezza: CSRF su tutti i form, rate‑limit login, security headers, cookie hardening
- Logging + pagine errore
- Database selezionabile: **SQLite** (default) oppure **PostgreSQL**
- Pagamenti seri con **Stripe Checkout + Webhook** (ordine `PAID` solo via webhook)

---

## Struttura cartella (attesa)

```
ecommerce/
  app.py
  config.py
  extensions.py
  logging_utils.py
  payments.py
  helpers.py
  db.py
  db_sqlite.py
  db_postgres.py
  routes/
    shop.py
    auth.py
    admin.py
    webhook.py
  templates/
    base.html
    home.html
    product.html
    cart.html
    login.html
    register.html
    admin.html
    my_orders.html
    pay_success.html
    pay_cancel.html
    errors/
      404.html
      403.html
      500.html
      csrf.html
  static/
    style.css
  requirements.txt
  README.md
```

> Se la tua struttura differisce, aggiusta i percorsi nel file system o nel README, ma i concetti restano identici.

---

# 1) Avvio locale (sviluppo)

## 1.1 Crea ambiente virtuale + installa dipendenze
Dentro la cartella `ecommerce/`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 1.2 Variabili ambiente minime (dev)
```bash
export SECRET_KEY="una_stringa_lunga_random"
export FLASK_DEBUG="1"
export DB_BACKEND="sqlite"
```

> Nota: `SECRET_KEY` deve essere lunga e random. In produzione non usare mai una key “dev”.

## 1.3 Avvio
```bash
python app.py
```

Apri: `http://127.0.0.1:5000`

---

# 2) Database: SQLite vs PostgreSQL

Il backend DB è selezionato da `DB_BACKEND`:
- `sqlite` (default)
- `postgres`

## 2.1 SQLite (default)
```bash
export DB_BACKEND="sqlite"
export SQLITE_PATH="store.db"   # opzionale (default: store.db)
python app.py
```

### Reset DB (quando cambi schema)
Se non ti pesa, è il modo più semplice in dev:
```bash
rm -f store.db
python app.py
```

## 2.2 PostgreSQL (opzionale)
Quando vuoi attivarlo:
```bash
export DB_BACKEND="postgres"
export DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/DBNAME"
python app.py
```

---

# 3) Admin: accesso e gestione prodotti

Per impostazione tipica:
- Admin demo: `admin@shop.local`
- Password demo: `admin123`

> Se vuoi cambiare credenziali, farai edit nel seeding DB (in `db_sqlite.py` / `db_postgres.py`).

Admin panel:
- `GET /admin` (visibile solo all’admin)
- Da lì puoi:
  - aggiungere prodotti (sku, nome, descrizione, categoria, image_url, prezzo)
  - attivare/disattivare prodotti
  - gestire stock

---

# 4) Pagamenti seri con Stripe (Checkout + Webhook)

## 4.1 Variabili ambiente Stripe (OBBLIGATORIE)
```bash
export STRIPE_SECRET_KEY="sk_test_..."
export STRIPE_WEBHOOK_SECRET="whsec_..."
export BASE_URL="http://127.0.0.1:5000"
```

- `BASE_URL` serve per costruire gli URL di ritorno di Stripe (`/pay/success` e `/pay/cancel`).
- In produzione deve essere HTTPS, es: `https://tuodominio.com`

## 4.2 Flusso corretto (production‑grade)
1) `POST /checkout` crea ordine `CREATED`, scala stock, svuota carrello
2) redirect a Stripe Checkout
3) Stripe invia evento a `POST /webhook`
4) il webhook verifica la firma e marca ordine `PAID`

**Importantissimo**: il webhook Stripe **non può** usare CSRF, quindi nel codice è escluso con `@csrf.exempt`.

---

## 4.3 Test webhook in locale (consigliato)
Per testare “come in produzione” serve inoltrare eventi Stripe al tuo server locale.

Approccio consigliato: **Stripe CLI**
- Avvia la tua app: `python app.py`
- In un altro terminale:

```bash
stripe login
stripe listen --forward-to localhost:5000/webhook
```

Il comando `listen` ti stampa un `whsec_...`: copialo in `STRIPE_WEBHOOK_SECRET`.

Poi prova un checkout e paga con carta test Stripe (es. 4242 4242 4242 4242).

---

# 5) Production deploy (VPS consigliato)

Di seguito la procedura “standard” su Ubuntu 22.04+.
Obiettivo: app stabile, HTTPS, zero interruzioni.

## 5.1 Pre‑requisiti VPS
- Ubuntu 22.04+ (o simile)
- Un dominio (es. `tuodominio.com`) che punta all’IP della VPS
- Porte 80 e 443 aperte nel firewall/provider

## 5.2 Copia progetto sulla VPS
Opzioni:
- `git clone ...`
- `scp -r ecommerce user@server:/path`

Assumiamo che tu abbia la cartella in `/srv/minishop/ecommerce`.

## 5.3 Setup Python + venv
```bash
sudo apt update
sudo apt install -y python3-venv python3-pip
cd /srv/minishop/ecommerce
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 5.4 Variabili ambiente production
Crea file `/etc/minishop.env`:

```bash
SECRET_KEY=una_stringa_molto_lunga_random
FLASK_DEBUG=0
COOKIE_SECURE=1

DB_BACKEND=sqlite
SQLITE_PATH=/var/lib/minishop/store.db

BASE_URL=https://tuodominio.com
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

> Se usi Postgres:
> - `DB_BACKEND=postgres`
> - `DATABASE_URL=postgresql://...`

Crea la cartella DB (se SQLite):
```bash
sudo mkdir -p /var/lib/minishop
sudo chown -R www-data:www-data /var/lib/minishop
```

## 5.5 Avvio con systemd + gunicorn
Crea `/etc/systemd/system/minishop.service`:

```ini
[Unit]
Description=MiniShop Flask App
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/srv/minishop/ecommerce
EnvironmentFile=/etc/minishop.env
ExecStart=/srv/minishop/ecommerce/.venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 app:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Abilita e avvia:
```bash
sudo systemctl daemon-reload
sudo systemctl enable minishop
sudo systemctl start minishop
sudo systemctl status minishop
```

Log live:
```bash
sudo journalctl -u minishop -f
```

## 5.6 HTTPS + reverse proxy

### Opzione A (consigliata): Caddy (HTTPS automatico)
Installa Caddy e crea `/etc/caddy/Caddyfile`:

```caddyfile
tuodominio.com {
  reverse_proxy 127.0.0.1:8000
}
```

Poi:
```bash
sudo systemctl restart caddy
```

Caddy gestisce Let’s Encrypt automaticamente.

### Opzione B: Nginx + Certbot (più manuale, ma standard)
- Nginx fa reverse proxy verso `127.0.0.1:8000`
- Certbot crea e rinnova certificati Let’s Encrypt

(Se vuoi, posso aggiungere nel README un blocco Nginx completo.)

## 5.7 Stripe Webhook in produzione
Nel dashboard Stripe imposta il webhook endpoint:
```
https://tuodominio.com/webhook
```

---

# 6) Deploy su Raspberry Pi (a casa)

È simile alla VPS (gunicorn + reverse proxy + HTTPS), ma con differenze importanti:
- devi fare **port forwarding** sul router (80/443 verso il Raspberry)
- serve un dominio o DDNS
- è più fragile e potenzialmente più rischioso di una VPS

Checklist Raspberry:
- sistema aggiornato
- firewall
- reverse proxy (Caddy/Nginx) + HTTPS
- tieni il DB e i backup con cura

---

# 7) Checklist “zero interruzioni” (pratica)

- ✅ `FLASK_DEBUG=0` in produzione
- ✅ `SECRET_KEY` lunga e segreta
- ✅ `COOKIE_SECURE=1` (solo con HTTPS)
- ✅ Avvio con `gunicorn` + `systemd` (auto-restart)
- ✅ Reverse proxy con HTTPS (Caddy/Nginx)
- ✅ Webhook Stripe su URL HTTPS pubblico
- ✅ Logging attivo (es: `logs/app.log` lato app + journald)
- ✅ Backup DB:
  - SQLite: copia file DB (a servizio fermo o con snapshot)
  - Postgres: `pg_dump`

---

# 8) Comandi rapidi

Dev (SQLite):
```bash
export SECRET_KEY="..."
export FLASK_DEBUG=1
export DB_BACKEND=sqlite
python app.py
```

Prod (systemd):
```bash
sudo systemctl restart minishop
sudo journalctl -u minishop -f
```
