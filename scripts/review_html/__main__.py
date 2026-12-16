"""Support both python3 -I /path/to/scripts/review_html and python3 -m scripts.review_html."""

from pathlib import Path
import sys

if __package__:
    from .cli import main
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from review_html.cli import main

sys.exit(main())
