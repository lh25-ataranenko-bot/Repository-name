from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


DEV_JWT_SECRET = "dev-only-secret-change-me-in-production-0123456789"
DEV_ADMIN_PASSWORD = "change-me-now"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="AUTOWISE_", extra="ignore")

    # "production" turns on the startup safety checks below.
    env: str = "development"

    database_url: str = "postgresql+psycopg://autowise:autowise@localhost:5432/autowise"
    jwt_secret: str = DEV_JWT_SECRET
    jwt_ttl_minutes: int = 60 * 24 * 7
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8081"]
    admin_email: str = "admin@autowise.local"
    admin_password: str = DEV_ADMIN_PASSWORD
    rate_limit_per_minute: int = 300
    login_attempts_per_15min: int = 5
    # Optional. Shares the catalogue cache version, rate limits and login lockout between API instances.
    redis_url: str = ""
    catalog_cache_ttl: int = 300

    # Email. Without smtp_host letters are only written to the log (development).
    app_url: str = "http://localhost:3000"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "AutoWise <no-reply@autowise.local>"
    smtp_starttls: bool = True
    # The website proxies /api/* to the backend, so the client IP arrives in X-Forwarded-For.
    # Keep True only while the API is reachable solely through that proxy.
    trust_forwarded_for: bool = True

    # Uploaded car photos (a persistent volume in production).
    media_dir: str = "media"

    # AI assistant. Without a key (here or ANTHROPIC_API_KEY) it answers with the rule-based picker.
    anthropic_api_key: str = ""
    assistant_model: str = "claude-opus-5-5"
    assistant_per_minute: int = 10

    # Default assumptions for cost calculations (editable by the user per request)
    # Fallback fuel prices, UAH per litre (АЗС24 averages for Ukraine on 30.12.2026); the live АЗС24 averages
    # replace them as soon as they are fetched (services/fuel.py).
    petrol_uah: float = 74.4
    diesel_uah: float = 86.8
    # Electricity, UAH per kWh. Household tariff fixed by the Cabinet of Ministers (resolution 1245) until
    # 30.04.2027: 4.32 by day, 2.16 at night on a two-zone meter. Public fast (DC) charging: index of about
    # 23.9 UAH/kWh in early December 2026 (press reviews); it changes often, so it is only a reference.
    kwh_uah: float = 4.32
    kwh_night_uah: float = 2.16
    kwh_public_uah: float = 23.9
    kwh_public_date: str = "2026-12"
    kwh_tariff_until: str = "2027-04-30"
    kwh_mixed_home_share: float = 0.7  # "mixed": 70 % at home, 30 % at public stations
    # Hydrogen, UAH per kg. Ukraine has no public hydrogen stations yet: EU pump price (about €14/kg).
    h2_uah: float = 650.0
    usd_rate: float = 41.6
    eur_rate: float = 48.3  # UAH per euro: prices can be shown in dollars, euros or hryvnias
    # Official NBU rates replace usd_rate/eur_rate as soon as they are fetched; these two are only the fallback.
    fx_online: bool = True
    fx_refresh_minutes: int = 60
    fx_timeout: float = 5.0
    fuel_online: bool = True
    fuel_refresh_minutes: int = 180
    fuel_timeout: float = 6.0
    km_per_year: int = 15000
    # VIN decoding: NHTSA vPIC (free, no key) adds the model and engine of North American cars. Off: offline decoding only.
    vin_online: bool = True
    vin_timeout: float = 6.0
    other_per_year: float = 250
    # Compulsory motor liability (ОСЦПВ) for a car up to 1.6 L, UAH a year; bigger engines pay more
    # (services/calc.osago_usd). A typical market figure: the visitor can type their own.
    osago_uah: float = 2600
    # Voluntary full cover (КАСКО), share of the car's price a year.
    kasko_pct: float = 3.0
    # Catalogue prices are new-car list prices, which mislead for used and discontinued cars. Until a used-car price
    # source exists they are not shown: budget filters are off and the cost calculator asks for the price instead.
    show_prices: bool = False
    # Empty: the calendar year. Set only to pin a year (tests, recalculating old reports).
    current_year: int | None = None


def production_problems(s: Settings) -> tuple[list[str], list[str]]:
    """(errors that must stop the start, warnings). Only checked when env == "production"."""
    errors, warnings = [], []
    if s.jwt_secret == DEV_JWT_SECRET or len(s.jwt_secret) < 32:
        errors.append("AUTOWISE_JWT_SECRET: задайте випадковий рядок щонайменше з 32 символів")
    if s.admin_password == DEV_ADMIN_PASSWORD or len(s.admin_password) < 12:
        errors.append("AUTOWISE_ADMIN_PASSWORD: задайте власний пароль щонайменше з 12 символів")
    if "autowise:autowise@" in s.database_url:
        errors.append("AUTOWISE_DATABASE_URL: змініть стандартний пароль бази даних")
    if not s.app_url.startswith("https://"):
        errors.append("AUTOWISE_APP_URL: адреса сайту має починатися з https://")
    if not s.smtp_host:
        warnings.append("AUTOWISE_SMTP_HOST не задано: листи (підтвердження пошти, відновлення пароля) не надсилатимуться")
    if not s.redis_url:
        warnings.append("AUTOWISE_REDIS_URL не задано: кеш і ліміти працюють лише в межах одного процесу")
    return errors, warnings


@lru_cache
def get_settings() -> Settings:
    return Settings()
