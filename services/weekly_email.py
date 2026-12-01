"""Send the weekly volunteer schedule email and daily open-shift alerts."""
from html import escape
from services.email_design import winter_email, button, change_card
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


WEEKLY_EMAIL_RECIPIENT       = "acrpetco86@googlegroups.com"
OPEN_SHIFT_EMAIL_RECIPIENT   = "acrpetco86@googlegroups.com"
CHANGE_NOTIFICATION_RECIPIENT = "acrpetco86@googlegroups.com"

_TD_BASE = "border-bottom:1px solid #eeebf2;padding:12px 8px;vertical-align:top;overflow-wrap:anywhere;"


def _cell(names, bg, highlight=False, closed=False):
    if closed:
        return f'<td style="{_TD_BASE}background:#eeedf1;"><strong>Closed</strong><br>No volunteers needed</td>'
    if not names:
        return f'<td style="{_TD_BASE}background:#fff1d4;color:#825414;font-weight:bold;">Need Volunteers</td>'
    style = f"{_TD_BASE}background:{bg};"
    if highlight:
        style += "border:2px solid #b88428;"
    return f'<td style="{style}">' + '<br>'.join(escape(name) for name in names) + '</td>'


def _build_table(all_weeks, highlight_date=None, highlight_shifts=None):
    hs = set(highlight_shifts or [])
    tables = []
    for week in all_weeks:
        ws, we = week['week_start'], week['week_end']
        label = f"{ws.strftime('%b %-d, %Y')} – {we.strftime('%b %-d, %Y')}"
        rows = [f'<h2 style="margin:24px 0 12px;color:#59456f;font-size:15px;">{label}</h2>',
                '<table aria-label="Volunteer schedule" width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse;table-layout:fixed;font-size:14px;">',
                '<tr style="background:#f1edf6;color:#746883;">'
                '<th scope="col" width="28%" style="padding:8px;text-align:left;">Day</th>'
                '<th scope="col" width="36%" style="padding:8px;text-align:left;">AM</th>'
                '<th scope="col" width="36%" style="padding:8px;text-align:left;">PM</th></tr>']
        for i, d in enumerate(week['week_dates']):
            sched = week['schedule'][d]
            bg = '#faf9fc' if i % 2 == 0 else '#ffffff'
            cells = [f'<th scope="row" style="{_TD_BASE}background:{bg};text-align:left;font-size:13px;">{d.strftime("%a")}<br>{d.strftime("%-m/%-d/%Y")}</th>']
            for shift in ('AM', 'PM'):
                slot = sched[shift]
                cells.append(_cell([u.name for u in slot['volunteers']], bg,
                                   d == highlight_date and shift in hs, slot.get('is_closed', False)))
            rows.append('<tr>' + ''.join(cells) + '</tr>')
        tables.append(''.join(rows) + '</table>')
    return ''.join(tables)


def _send_gmail(app, recipient, subject, html_body):
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    smtp_user = app.config.get("GMAIL_SMTP_USER", "")
    smtp_password = app.config.get("GMAIL_SMTP_PASSWORD", "")

    if not smtp_user or not smtp_password:
        raise ValueError("GMAIL_SMTP_USER and GMAIL_SMTP_PASSWORD not configured")

    msg = MIMEMultipart("alternative")
    msg["to"] = recipient
    msg["from"] = smtp_user
    msg["subject"] = subject
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        app.logger.info("Email sent successfully to %s: %s", recipient, subject)
    except Exception as e:
        app.logger.error("Failed to send email to %s: %s", recipient, str(e), exc_info=True)
        raise


# ── Weekly schedule email ─────────────────────────────────────────────────────

def send_weekly_schedule_email(app, recipient=None):
    """Build and send the 3-week schedule email. Safe to call from background threads."""
    with app.app_context():
        return _send_weekly_schedule_email(app, recipient=recipient)


def _send_weekly_schedule_email(app, recipient=None):
    from routes.schedule_routes import get_week_start, get_week_dates, build_schedule
    from zoneinfo import ZoneInfo
    from datetime import datetime

    ny_now = datetime.now(ZoneInfo("America/New_York"))
    today = ny_now.date()
    week_start = get_week_start(today)

    all_weeks = []
    for i in range(3):
        ws = week_start + timedelta(weeks=i)
        wd = get_week_dates(ws)
        all_weeks.append({
            "week_start": ws,
            "week_end": ws + timedelta(days=6),
            "week_dates": wd,
            "schedule": build_schedule(wd, None),
        })

    start_label = week_start.strftime("%b %-d")
    end_label   = (week_start + timedelta(days=20)).strftime("%b %-d")
    subject     = f"ACR Schedule for {start_label} - {end_label}"

    app_url = "https://acr-schedule.onrender.com/login"
    public_schedule_url = "https://acr-schedule.onrender.com/public"
    procedures_url = (
        "https://docs.google.com/document/d/e/"
        "2PACX-1vQv4SN1q_8k4F51oN3MmrDqv1CYDIZ1cowAdF7YwmURoUp1lVa40yin52SDs6k1Gn83WtkdA8iH42wi"
        "/pub?urp=gmail_link"
    )
    table_html = _build_table(all_weeks)
    html_body = winter_email(
        'Your upcoming schedule',
        f"{week_start.strftime('%B %-d, %Y')} – {(week_start + timedelta(days=20)).strftime('%B %-d, %Y')}",
        '<p style="margin:0;">Here is the schedule for the next three weeks:</p>'
        + button('Open the schedule', public_schedule_url)
        + f'<p style="font-size:14px;"><a style="color:#70558e;" href="{app_url}">Access the app</a> · '
          f'<a style="color:#70558e;" href="{procedures_url}">Volunteer Procedures</a></p>'
        + table_html,
    )

    target_recipient = recipient or WEEKLY_EMAIL_RECIPIENT
    _send_gmail(app, target_recipient, subject, html_body)
    app.logger.info("Weekly schedule email sent – %s", subject)
    return {"recipient": target_recipient, "subject": subject}


# ── Daily open-shift alert ────────────────────────────────────────────────────

def _open_shifts_for_date(target_date, override_open=None):
    """
    Return list of shift types ('AM', 'PM') with 0 volunteers on target_date.
    override_open: if provided, use this list instead of querying the DB (for testing).
    """
    if override_open is not None:
        return list(override_open)
    from routes.schedule_routes import build_schedule
    sched = build_schedule([target_date], None)
    return [st for st in ("AM", "PM") if not sched[target_date][st].get("is_closed", False) and sched[target_date][st]["count"] == 0]


def _open_shift_subject(open_shifts, target_date):
    date_str = target_date.strftime("%-m/%-d")
    day_str  = target_date.strftime("%a")
    if len(open_shifts) == 2:
        return f"AM and PM shifts are open on {date_str} ({day_str}) - can anyone cover?"
    shift = open_shifts[0]
    return f"{shift} shift is open on {date_str} ({day_str}) - can anyone cover?"


def send_open_shift_alert(app, target_date, open_shifts):
    """Send the open-shift alert for target_date. open_shifts is ['AM'], ['PM'], or ['AM','PM']."""
    from routes.schedule_routes import get_week_start, get_week_dates, build_schedule

    week_start = get_week_start(target_date)
    week_dates = get_week_dates(week_start)
    schedule   = build_schedule(week_dates, None)
    all_weeks  = [{
        "week_start": week_start,
        "week_end":   week_start + timedelta(days=6),
        "week_dates": week_dates,
        "schedule":   schedule,
    }]

    subject  = _open_shift_subject(open_shifts, target_date)
    table    = _build_table(all_weeks, highlight_date=target_date, highlight_shifts=open_shifts)
    shift_label = ' and '.join(open_shifts) + (' shifts' if len(open_shifts) > 1 else ' shift')
    html_body = winter_email(
        'Can you lend a paw?', 'An upcoming shift needs volunteers',
        f'<div style="background:#fff7e7;border:1px solid #edddb4;border-radius:10px;padding:16px;color:#654816;">'
        f'<p style="margin:0 0 8px;font-weight:bold;">{target_date.strftime("%A, %B %-d, %Y")}</p>'
        f'<p style="margin:0 0 8px;font-size:22px;font-weight:bold;">{escape(shift_label)} · No volunteers yet</p>'
        '<p style="margin:0;">Please let the group know if you can cover. Thanks!</p></div>'
        + button('View the schedule', 'https://acr-schedule.onrender.com/login') + table,
    )

    _send_gmail(app, OPEN_SHIFT_EMAIL_RECIPIENT, subject, html_body)
    app.logger.info("Open-shift alert sent – %s", subject)
    return {"recipient": OPEN_SHIFT_EMAIL_RECIPIENT, "subject": subject}


def check_and_send_open_shift_alert(app):
    """Scheduled job: runs at 10am ET. Sends alert if shifts 2 days out have no volunteers."""
    with app.app_context():
        ny_now = datetime.now(ZoneInfo("America/New_York"))
        target_date = ny_now.date() + timedelta(days=2)
        open_shifts = _open_shifts_for_date(target_date)
        if open_shifts:
            send_open_shift_alert(app, target_date, open_shifts)
        else:
            app.logger.info("Open-shift check: all shifts covered for %s", target_date)


def send_schedule_change_email(app, changed_by_name, adds, removes, is_admin, changed_by_email):
    """Send notification of schedule changes to the group."""
    with app.app_context():
        return _send_schedule_change_email(app, changed_by_name, adds, removes, is_admin, changed_by_email)


def _send_schedule_change_email(app, changed_by_name, adds, removes, is_admin, changed_by_email):
    """Build and send schedule change notification email."""
    from zoneinfo import ZoneInfo
    from datetime import datetime

    change_count = len(removes) + len(adds)
    subject = f"Schedule Update: {change_count} change{'s' if change_count != 1 else ''}"
    change_html = ''.join(change_card(r, False) for r in removes)
    change_html += ''.join(change_card(a, True) for a in adds)
    html_body = winter_email(
        'Schedule updated', f"{change_count} change{'s' if change_count != 1 else ''} to the volunteer schedule",
        f'<p style="margin:0;font-weight:bold;">Updated by {escape(changed_by_name)}</p>'
        f'<p style="margin:4px 0 20px;color:#81778c;overflow-wrap:anywhere;">{escape(changed_by_email)}</p>'
        + change_html + button('View the schedule', 'https://acr-schedule.onrender.com/login'),
    )

    _send_gmail(app, CHANGE_NOTIFICATION_RECIPIENT, subject, html_body)
    app.logger.info("Schedule change email sent by %s – %s", changed_by_name, subject)
    return {"recipient": CHANGE_NOTIFICATION_RECIPIENT, "subject": subject}
