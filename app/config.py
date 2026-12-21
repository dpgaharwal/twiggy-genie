import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    def __init__(self) -> None:
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./twiggy.db")
        self.jwt_secret = os.getenv("JWT_SECRET", "dev-only-secret")
        self.jwt_algorithm = "HS256"
        self.jwt_ttl_minutes = int(os.getenv("JWT_TTL_MINUTES", "1440"))
        self.confirmation_ttl_minutes = int(os.getenv("CONFIRMATION_TTL_MINUTES", "10"))
        self.travel_speed_kmph = float(os.getenv("TRAVEL_SPEED_KMPH", "18"))
        self.max_order_total = int(os.getenv("MAX_ORDER_TOTAL", "2000"))
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        self.default_city = os.getenv("DEFAULT_CITY", "Bengaluru")
        # Opening hours are display info. The dataset's is_open flag decides what can be ordered.
        self.enforce_open_hours = os.getenv("ENFORCE_OPEN_HOURS", "false").lower() == "true"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


settings = Settings()

# Rough city centres, used when a user signs up without a delivery address.
CITY_CENTRES = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}
