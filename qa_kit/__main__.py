import sys

from qa_kit.cli import main

if hasattr(sys.stdout, "reconfigure"):
    # Garante UTF-8 no terminal (Windows usa cp1252 por padrão, e os textos têm acentos).
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.exit(main())
