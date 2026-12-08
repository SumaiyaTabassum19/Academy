from pathlib import Path

p = Path(r"C:\Projects\MTNS\mtns-academy-backend\app\modules\consultancy\infrastructure\persistence\models.py")
s = p.read_text(encoding="utf-8")
s = s.replace("\ufeff", "")

if "from datetime import datetime" not in s:
    s = "from datetime import datetime\n" + s

p.write_text(s, encoding="utf-8")
print("BOM REMOVED; DATETIME IMPORT VERIFIED")
