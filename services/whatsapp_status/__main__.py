"""Allow running as python -m services.whatsapp_status."""

from services.whatsapp_status.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
