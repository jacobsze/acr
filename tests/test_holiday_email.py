import unittest
from contextlib import nullcontext
from datetime import date, timedelta
from types import SimpleNamespace, ModuleType
from unittest.mock import Mock, patch
from services import weekly_email as emails


class HolidayEmailTest(unittest.TestCase):
    def setUp(self):
        self.app = SimpleNamespace(logger=Mock(), app_context=lambda: nullcontext())
        self.routes = ModuleType('routes.schedule_routes')
        self.routes.get_week_start = lambda d: d - timedelta(days=(d.weekday()+1)%7)
        self.routes.get_week_dates = lambda d: [d+timedelta(days=i) for i in range(7)]
        def schedule(days, user):
            return {d: {'AM': {'volunteers':[SimpleNamespace(name='Alex <Morgan> & Co')], 'count':1},
                        'PM': {'volunteers':[], 'count':0, 'is_closed':d.weekday()==3}} for d in days}
        self.routes.build_schedule = schedule
        self.patch = patch.dict('sys.modules', {'routes.schedule_routes':self.routes})
        self.patch.start()
        self.addCleanup(self.patch.stop)

    @patch.object(emails, '_send_gmail')
    def test_weekly_preserves_three_weeks_links_and_recipient(self, send):
        emails.send_weekly_schedule_email(self.app, 'preview@example.com')
        _, to, subject, body = send.call_args.args
        self.assertEqual(to, 'preview@example.com')
        self.assertTrue(subject.startswith('ACR Schedule for '))
        self.assertEqual(body.count('aria-label="Volunteer schedule"'), 3)
        self.assertEqual(body.count('scope="row"'), 21)
        self.assertIn('/public',body)
        self.assertIn('Volunteer Procedures',body)
        self.assertIn('Alex &lt;Morgan&gt; &amp; Co',body)
        self.assertEqual(body.count('<strong>Closed</strong>'),3)
        self.assertIn('email-winter-snow.png',body)

    @patch.object(emails, '_send_gmail')
    def test_alert_keeps_subject_and_both_shifts(self, send):
        emails.send_open_shift_alert(self.app,date(2026,12,2),['AM','PM'])
        _, to, subject, body = send.call_args.args
        self.assertEqual(to, emails.OPEN_SHIFT_EMAIL_RECIPIENT)
        self.assertEqual(subject,'AM and PM shifts are open on 12/2 (Wed) - can anyone cover?')
        self.assertIn('AM and PM shifts · No volunteers yet',body)
        self.assertIn('12/2/2026',body)
        self.assertIn('Need Volunteers',body)
        self.assertIn('email-winter-lights.png',body)

    @patch.object(emails, '_send_gmail')
    def test_changes_escape_names_and_preserve_details(self, send):
        change = dict(name='Jamie <Chen>',date=date(2026,12,5),shift_type='PM')
        emails.send_schedule_change_email(self.app,'Jordan & Co',[change],[change],True,'jordan@example.com')
        _, to, subject, body = send.call_args.args
        self.assertEqual(to,emails.CHANGE_NOTIFICATION_RECIPIENT)
        self.assertEqual(subject,'Schedule Update: 2 changes')
        for value in ('REMOVED','ADDED','Jamie &lt;Chen&gt;','Jordan &amp; Co','Saturday, December 5, 2026 · PM shift','jordan@example.com'):
            self.assertIn(value,body)
        self.assertNotIn('<Chen>',body)

    def test_closed_shift_never_displays_open_callout(self):
        self.assertNotIn('Need Volunteers',emails._cell([], '#fff', True, True))
        self.assertIn('Closed',emails._cell([], '#fff', True, True))

    @patch.object(emails, '_send_gmail')
    def test_single_change_and_single_shift_wording(self, send):
        emails.send_open_shift_alert(self.app,date(2026,12,2),['PM'])
        self.assertIn('PM shift · No volunteers yet',send.call_args.args[3])
        emails.send_schedule_change_email(self.app,'Jordan',[],[dict(name='Alex',date=date(2026,12,5),shift_type='PM')],True,'j@example.com')
        self.assertEqual(send.call_args.args[2],'Schedule Update: 1 change')
        self.assertIn('1 change to the volunteer schedule',send.call_args.args[3])

if __name__ == '__main__':
    unittest.main()
