import unittest
from datetime import date
from unittest.mock import patch
from flask import Flask, g
from models import db, User, RegularSchedule, ShiftAssignment, ScheduleChangeLog, ShiftClosure
from routes.schedule_routes import home


class FixedDate(date):
    @classmethod
    def today(cls):
        return cls(2026, 12, 7)


class HomeScheduleTest(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(SQLALCHEMY_DATABASE_URI='sqlite://', MAX_VOLUNTEERS_PER_SHIFT=3)
        db.init_app(self.app)
        self.ctx = self.app.test_request_context('/')
        self.ctx.push()
        db.create_all()
        self.claudia = User(name='Claudia', email='claudia@example.com')
        self.other = User(name='Christina', email='christina@example.com')
        db.session.add_all([self.claudia, self.other])
        db.session.flush()
        for user in (self.claudia, self.other):
            db.session.add(RegularSchedule(user_id=user.id, day_of_week=4, shift_type='AM'))
        db.session.commit()
        g.effective_user = self.claudia
        self.day = date(2026, 12, 25)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def remove(self, user):
        db.session.add(ScheduleChangeLog(log_type='upcoming', action='remove', date=self.day,
                                        shift_type='AM', volunteer_id=user.id, volunteer_name=user.name))
        db.session.commit()

    def shifts(self):
        with patch('routes.schedule_routes.date', FixedDate), patch('routes.schedule_routes.render_template') as render:
            home.__wrapped__()
            return {d['date']:d['shifts'] for d in render.call_args.kwargs['days']}

    def test_removed_regular_shift_does_not_reappear_on_home(self):
        self.remove(self.claudia)
        shifts = self.shifts()
        self.assertNotIn(self.day, shifts)
        self.assertIn(date(2026,12,18), shifts)
        self.assertEqual(ShiftAssignment.query.count(),0)
        self.assertEqual(RegularSchedule.query.count(),2)
        self.assertEqual(ScheduleChangeLog.query.count(),1)

    def test_removed_coworker_is_not_shown(self):
        self.remove(self.other)
        self.assertEqual(self.shifts()[self.day][0]['others'], [])

    def test_explicit_readd_after_removal_is_shown(self):
        self.remove(self.claudia)
        db.session.add(ShiftAssignment(user_id=self.claudia.id,date=self.day,shift_type='AM'))
        db.session.commit()
        self.assertIn(self.day,self.shifts())

    def test_closed_shift_with_assignment_is_hidden(self):
        db.session.add(ShiftAssignment(user_id=self.claudia.id,date=self.day,shift_type='AM'))
        db.session.add(ShiftClosure(date=self.day,shift_type='AM'))
        db.session.commit()
        self.assertNotIn(self.day,self.shifts())
        self.assertEqual(ShiftAssignment.query.count(),1)

    def test_actual_assignments_take_precedence_over_regular(self):
        db.session.add(ShiftAssignment(user_id=self.other.id,date=self.day,shift_type='AM'))
        db.session.commit()
        self.assertNotIn(self.day,self.shifts())

if __name__ == '__main__':
    unittest.main()
