"""Konstanten der Integration EET SolMate (lokal)."""

DOMAIN = "solmate_local"

DEFAULT_PORT = 5825
DEFAULT_SCAN_INTERVAL = 10
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 300

# Längere Lücken zwischen zwei Messungen werden bei der Energie nicht mitgezählt.
MIN_ENERGY_GAP = 60
