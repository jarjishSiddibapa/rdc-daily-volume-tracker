"""Regression checks for authentication and session boundaries."""

import os
from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch

from flask import Flask

from app import bcrypt, db, load_active_user
from app.models import ApiToken, User
from app.routes.auth import _external_url, _is_safe_next, auth_bp
from app.services.api_tokens import authenticate, issue_token, verify_token


class SecurityBoundaryTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Flask(__name__)
        cls.app.config.update(
            SQLALCHEMY_DATABASE_URI="sqlite://",
            SQLALCHEMY_TRACK_MODIFICATIONS=False,
            SECRET_KEY="test",
            SERVER_NAME=None,
        )
        db.init_app(cls.app)
        bcrypt.init_app(cls.app)
        cls.app.register_blueprint(auth_bp)

    def setUp(self):
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def _user(self, username="alice", active=True):
        user = User(username=username, email=f"{username}@example.com", is_active_user=active)
        user.set_password("correct horse battery")
        db.session.add(user)
        db.session.commit()
        return user

    def test_deactivated_user_loses_existing_session(self):
        user = self._user()
        self.assertEqual(load_active_user(str(user.id)).username, "alice")

        user.is_active_user = False
        db.session.commit()
        self.assertIsNone(load_active_user(str(user.id)))

        db.session.delete(user)
        db.session.commit()
        self.assertIsNone(load_active_user(str(user.id)))

    def test_api_token_stops_working_with_its_owner(self):
        user = self._user()
        raw, _ = issue_token(user)
        self.assertIsNotNone(verify_token(raw))

        user.is_active_user = False
        db.session.commit()
        self.assertIsNone(verify_token(raw))

        user.is_active_user = True
        db.session.commit()
        self.assertIsNotNone(verify_token(raw))

        # Deleting the user sets created_by to NULL on MySQL; mirror that here.
        ApiToken.query.update({"created_by": None})
        db.session.commit()
        self.assertIsNone(verify_token(raw))

    def test_expired_token_is_still_rejected(self):
        user = self._user()
        raw, token = issue_token(user)
        token.expires_at = datetime.utcnow() - timedelta(minutes=1)
        db.session.commit()
        self.assertIsNone(verify_token(raw))

    def test_unknown_user_still_pays_for_a_password_check(self):
        self._user()
        with patch.object(User, "burn_password_check") as burn:
            self.assertIsNone(authenticate("nobody", "whatever"))
            burn.assert_called_once_with("whatever")
            burn.reset_mock()
            self.assertIsNone(authenticate("alice", "wrong password"))
            burn.assert_not_called()
        User.burn_password_check("anything")  # the real helper must not raise

    def test_next_target_must_be_a_same_site_path(self):
        for good in ("/plants", "/plants?x=1", "/"):
            self.assertTrue(_is_safe_next(good), good)
        for bad in ("", "plants", "//evil.example", "/\\evil.example", "\\\\evil.example",
                    "https://evil.example", "javascript:alert(1)", "/ok\\@evil.example"):
            self.assertFalse(_is_safe_next(bad), bad)

    def test_reset_link_ignores_a_forged_host_when_base_url_is_set(self):
        forged = {"base_url": "http://evil.example"}
        with patch.dict(os.environ, {"APP_BASE_URL": "https://tracker.example.com/"}):
            with self.app.test_request_context("/forgot-password", **forged):
                link = _external_url("auth.reset_password_page", token="abc")
        self.assertEqual(link, "https://tracker.example.com/reset-password/abc")

        env = {k: v for k, v in os.environ.items() if k != "APP_BASE_URL"}
        with patch.dict(os.environ, env, clear=True):
            with self.app.test_request_context("/forgot-password", **forged):
                link = _external_url("auth.reset_password_page", token="abc")
        self.assertEqual(link, "http://evil.example/reset-password/abc")  # fallback: request host
