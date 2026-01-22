from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect

# CSRF globale (inizializzato in app.py con csrf.init_app(app))
csrf = CSRFProtect()

# Rate limiter globale (come già avevi)
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "60 per hour"],
    storage_uri="memory://",  # ok per dev/1 server; in produzione userai Redis
)