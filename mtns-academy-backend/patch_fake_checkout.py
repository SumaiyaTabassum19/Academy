from pathlib import Path

p = Path("app/modules/payment/api/public_router.py")
s = p.read_text(encoding="utf-8")

old = """        enrollment_repo=Depends(get_enrollment_repo),
        event_bus=Depends(get_event_bus),
    ):
        \"\"\"Simulate a payment through the fake gateway.\"\"\"
"""

new = """        enrollment_repo=Depends(get_enrollment_repo),
        event_bus=Depends(get_event_bus),
        counseling_booking_repo=Depends(get_counseling_booking_repo),
    ):
        \"\"\"Simulate a payment through the fake gateway.\"\"\"
"""

if new in s:
    print("ALREADY PATCHED: fake_checkout dependency exists.")
elif old in s:
    backup = p.with_suffix(p.suffix + ".fake-checkout.bak")
    backup.write_text(s, encoding="utf-8")
    s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")
    print("PATCHED: fake_checkout counselling dependency.")
    print("BACKUP:", backup)
else:
    raise SystemExit("ERROR: Expected fake_checkout signature not found. No changes made.")
