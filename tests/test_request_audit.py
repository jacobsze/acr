import os
import unittest
from datetime import datetime
from unittest.mock import patch
from flask import Flask
from sqlalchemy import text
from models import db, ScheduleChangeLog
from services.request_audit import client_ip_details
from app import _migrate_schema


class RequestAuditTest(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite://'
        db.init_app(self.app)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.ctx.pop()

    def add_log(self, log_type='upcoming'):
        log = ScheduleChangeLog(log_type=log_type, shift_type='PM', action='remove')
        db.session.add(log)
        db.session.commit()
        return log

    def test_render_edge_ip_and_browser_on_all_schedule_logs(self):
        with patch.dict(os.environ, {'RENDER':'true'}), self.app.test_request_context(
            '/schedule/bulk_save', method='POST', headers={
                'CF-Connecting-IP':'2001:db8::123', 'X-Forwarded-For':'198.51.100.10, 10.0.0.1',
                'User-Agent':'Test mobile browser'}, environ_base={'REMOTE_ADDR':'10.0.0.2'}):
            for log_type in ('upcoming', 'regular'):
                log = self.add_log(log_type)
                self.assertEqual(log.ip_address, '2001:db8::123')
                self.assertEqual(log.ip_source, 'CF-Connecting-IP')
                self.assertEqual(log.user_agent, 'Test mobile browser')
                self.assertEqual(log.request_path, '/schedule/bulk_save')

    def test_forwarded_fallback_and_invalid_headers(self):
        with patch.dict(os.environ, {'RENDER':'true'}), self.app.test_request_context('/', headers={
            'CF-Connecting-IP':'invalid', 'X-Forwarded-For':'203.0.113.5, 10.0.0.1'}):
            self.assertEqual(client_ip_details(), ('203.0.113.5','X-Forwarded-For'))

    def test_direct_connections_ignore_forwarding_headers(self):
        with patch.dict(os.environ, {'RENDER':'false'}), self.app.test_request_context('/', headers={
            'CF-Connecting-IP':'203.0.113.5'}, environ_base={'REMOTE_ADDR':'127.0.0.1'}):
            self.assertEqual(client_ip_details(), ('127.0.0.1','connection'))

    def test_background_logs_have_no_invented_request_metadata(self):
        log = self.add_log()
        self.assertIsNone(log.ip_address)
        self.assertIsNone(log.user_agent)
        self.assertIsNone(log.request_path)

    def test_eastern_dates_and_daylight_saving(self):
        winter = ScheduleChangeLog(changed_at=datetime(2026,12,11,3,43,44))
        summer = ScheduleChangeLog(changed_at=datetime(2026,7,11,3,43,44))
        self.assertEqual(winter.changed_at_eastern.strftime('%Y-%m-%d %H:%M:%S %Z'), '2026-12-10 22:43:44 EST')
        self.assertEqual(summer.changed_at_eastern.strftime('%Y-%m-%d %H:%M:%S %Z'), '2026-07-10 23:43:44 EDT')

    def test_existing_database_upgrade_preserves_history_and_is_repeatable(self):
        with db.engine.begin() as conn:
            conn.execute(text('DROP TABLE schedule_change_log'))
            conn.execute(text('CREATE TABLE schedule_change_log (id INTEGER PRIMARY KEY, changed_at TIMESTAMP)'))
            conn.execute(text("INSERT INTO schedule_change_log VALUES (1, '2026-12-11 03:43:44')"))
        _migrate_schema(self.app)
        _migrate_schema(self.app)
        with db.engine.connect() as conn:
            row = conn.execute(text('SELECT changed_at, ip_address, user_agent, request_path FROM schedule_change_log')).one()
            self.assertEqual(row[0], '2026-12-11 03:43:44')
            self.assertEqual(tuple(row[1:]), (None,None,None))

if __name__ == '__main__':
    unittest.main()
