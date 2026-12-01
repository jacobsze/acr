"""Shared, static winter presentation for volunteer emails."""
from html import escape

APP_URL = 'https://acr-schedule.onrender.com'


def button(label, url):
    return f'''<table role="presentation" cellspacing="0" cellpadding="0" style="margin:20px 0;"><tr><td bgcolor="#70558e" style="border-radius:8px;padding:13px 18px;"><a href="{escape(url, quote=True)}" style="color:#ffffff;font-size:16px;font-weight:bold;text-decoration:none;display:inline-block;">{escape(label)}</a></td></tr></table>'''


def winter_email(title, subtitle, content):
    """Keep all meaningful text outside decorative images for image-blocking clients."""
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0;padding:0;background:#eeedf3;color:#302c3c;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.5;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" bgcolor="#eeedf3"><tr><td align="center" style="padding:20px 8px;">
<!--[if mso]><table role="presentation" width="600"><tr><td><![endif]-->
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px;background:#ffffff;border:1px solid #dedbe7;border-radius:16px;">
<tr><td bgcolor="#f2edf7" style="border-radius:16px 16px 0 0;"><img src="{APP_URL}/static/email-winter-lights.png" width="600" alt="" style="display:block;width:100%;max-width:600px;height:auto;border:0;"></td></tr>
<tr><td bgcolor="#f2edf7" style="padding:22px 24px 0;">
<p style="margin:0 0 10px;color:#72598e;font-size:12px;font-weight:bold;letter-spacing:1px;">ANJELLICLE CATS RESCUE</p>
<h1 style="margin:0 0 8px;color:#40314f;font-size:28px;line-height:1.2;">{escape(title)}</h1>
<p style="margin:0;color:#6d6178;">{escape(subtitle)}</p></td></tr>
<tr><td bgcolor="#f2edf7"><img src="{APP_URL}/static/email-winter-snow.png" width="600" alt="" style="display:block;width:100%;max-width:600px;height:auto;border:0;"></td></tr>
<tr><td style="padding:12px 24px 24px;">{content}
<div style="border-top:1px solid #e8e4ee;margin-top:28px;padding-top:18px;">
<p style="margin:0;color:#70558e;font-weight:bold;">Thank you for caring for our cats.</p>
<p style="margin:4px 0 0;color:#81778c;font-size:14px;">A little extra warmth this winter.</p></div>
</td></tr></table><!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>'''


def change_card(change, added):
    label, bg, color = ('Added','#edf6f0','#32704b') if added else ('Removed','#faf1f2','#a03e4c')
    return f'''<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin:14px 0;"><tr><td bgcolor="{bg}" style="padding:16px 18px;border-radius:9px;">
<p style="margin:0 0 6px;color:{color};font-size:12px;font-weight:bold;">{label.upper()}</p>
<p style="margin:0 0 4px;font-size:20px;font-weight:bold;overflow-wrap:anywhere;">{escape(change['name'])}</p>
<p style="margin:0;">{change['date'].strftime('%A, %B %-d, %Y')} · {escape(change['shift_type'])} shift</p>
</td></tr></table>'''
