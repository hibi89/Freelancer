from pathlib import Path
from tempfile import TemporaryDirectory
from ax_web_inspector.report_paths import report_digest

with TemporaryDirectory(prefix="axwi-report-identity-") as root:
    root = Path(root)
    for index in range(12):
        path = root / f"{index}.txt"
        path.write_text("report-data", encoding="utf-8")
        try:
            print(index, "PASS", report_digest(path))
        except Exception as exc:
            print(index, "FAIL", type(exc).__name__, str(exc))