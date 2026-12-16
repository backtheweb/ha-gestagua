"""Constants for the Gestagua Bluesphere integration."""
from datetime import timedelta

DOMAIN = "gestagua"

CONF_CONTRACT = "contract"
CONF_BACKFILL_DAYS = "backfill_days"
CONF_LEAK_THRESHOLD = "leak_threshold"

DEFAULT_BACKFILL_DAYS = 365
DEFAULT_LEAK_THRESHOLD = 2  # litres per hour

# Telereadings arrive one day late, so there is no point polling often.
UPDATE_INTERVAL = timedelta(hours=3)
# Hours re-fetched on every update, to pick up readings that arrive late.
REFETCH_HOURS = 72
# Maximum span requested from the API in a single call.
CHUNK_DAYS = 31
