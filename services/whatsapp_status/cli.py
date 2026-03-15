"""
CLI for WhatsApp Status service.

Usage:
    python -m services.whatsapp_status set-text "Hello world"
    python -m services.whatsapp_status set-image /path/to/image.jpg [--caption "Caption"]
"""

import argparse
import sys
from pathlib import Path

# Ensure OpenClaw root is on path when run as __main__
if __name__ == "__main__":
    _root = Path(__file__).resolve().parent.parent.parent
    if str(_root) not in sys.path:
        sys.path.insert(0, str(_root))

from services.whatsapp_status.service import WhatsAppStatusService


def main() -> int:
    parser = argparse.ArgumentParser(description="Set WhatsApp status (text or image)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    text_parser = subparsers.add_parser("set-text", help="Post a text status")
    text_parser.add_argument("text", type=str, help="Status text")

    image_parser = subparsers.add_parser("set-image", help="Post an image status")
    image_parser.add_argument("path", type=Path, help="Path to image file")
    image_parser.add_argument("--caption", type=str, default=None, help="Optional caption")

    args = parser.parse_args()

    service = WhatsAppStatusService()

    if args.command == "set-text":
        result = service.set_text_status(args.text)
    elif args.command == "set-image":
        result = service.set_image_status(args.path, caption=args.caption)
    else:
        print("Unknown command", file=sys.stderr)
        return 1

    print(result.message or str(result.kind))
    if result.success:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
