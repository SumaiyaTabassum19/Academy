from html import escape


def render_verification_email(
    *,
    recipient_name: str,
    service_name: str,
    request_reference: str,
    submitted_at: str,
    website_url: str,
) -> tuple[str, str]:
    name = escape(recipient_name or "Valued Client")
    service = escape(service_name)
    reference = escape(request_reference)
    submitted = escape(submitted_at)
    website = escape(website_url.rstrip("/"))

    subject_body = (
        f"Dear {recipient_name or 'Valued Client'},\n\n"
        f"Thank you for choosing MTNS Academy. Your {service_name} "
        "service request has been successfully received.\n\n"
        f"Request Reference: {request_reference}\n"
        f"Service: {service_name}\n"
        f"Submitted: {submitted_at}\n"
        "Current Status: Received — Pending Admin Review\n\n"
        "Our team will review your submitted information and contact "
        "you with the next steps. No payment is required at this stage.\n\n"
        "Regards,\nMTNS Academy\n"
        "Professional Learning & Technology Services"
    )

    html = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:24px 10px;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif;color:#172033">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:620px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:12px;overflow:hidden">
<tr><td style="background:#172554;padding:25px 30px;color:#ffffff">
  <div style="font-size:25px;font-weight:700;letter-spacing:1px">MTNS ACADEMY</div>
  <div style="font-size:12px;color:#cbd5e1;margin-top:6px">Professional Learning &amp; Technology Services</div>
</td></tr>
<tr><td style="padding:32px 30px">
  <div style="font-size:21px;font-weight:700;color:#172554;margin-bottom:20px">Your Service Request Has Been Received</div>
  <p style="font-size:15px;line-height:1.7">Dear {name},</p>
  <p style="font-size:15px;line-height:1.7;color:#475569">Thank you for choosing MTNS Academy. We are pleased to confirm that your service request has been successfully received.</p>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;margin:22px 0">
    <tr><td style="padding:18px 20px">
      <div style="font-size:12px;color:#64748b;text-transform:uppercase;letter-spacing:.6px;margin-bottom:12px">Request Details</div>
      <p style="margin:8px 0;font-size:14px"><strong>Service:</strong> {service}</p>
      <p style="margin:8px 0;font-size:14px"><strong>Reference ID:</strong> {reference}</p>
      <p style="margin:8px 0;font-size:14px"><strong>Submitted:</strong> {submitted}</p>
      <p style="margin:8px 0;font-size:14px"><strong>Status:</strong> Received — Pending Admin Review</p>
    </td></tr>
  </table>
  <p style="font-size:14px;line-height:1.7;color:#475569">Our team will review your submitted information and contact you regarding the next steps. No payment is required at this stage.</p>
  <p style="margin-top:26px"><a href="{website}" style="display:inline-block;background:#1d4ed8;color:#ffffff;text-decoration:none;padding:13px 22px;border-radius:6px;font-size:14px;font-weight:700">Visit MTNS Academy</a></p>
  <p style="font-size:14px;line-height:1.7;margin-top:28px">Regards,<br><strong>MTNS Academy Team</strong></p>
</td></tr>
<tr><td style="background:#f8fafc;border-top:1px solid #e2e8f0;padding:20px 30px;text-align:center">
  <div style="font-size:12px;color:#64748b">MTNS Academy · Official Service Communication</div>
  <div style="font-size:11px;color:#94a3b8;margin-top:7px">This is an automated confirmation email. Please contact our support team if you need assistance.</div>
</td></tr>
</table>
</body></html>"""

    return subject_body, html
