# Part of Odoo. See LICENSE file for full copyright and licensing details.
from datetime import datetime, timedelta
from freezegun import freeze_time

from odoo.exceptions import AccessError, ValidationError
from odoo.sql_db import BaseCursor
from odoo.tests.common import new_test_user, TransactionCase


class TestIrAccessToken(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.IrAccessToken = cls.env['ir.access.token']

        cls.admin = new_test_user(cls.env, 'Test Admin', groups='base.group_erp_manager')
        cls.user_1 = new_test_user(cls.env, 'Test User 1')
        cls.user_2 = new_test_user(cls.env, 'Test User 2')

        cls.model_no_su = cls.env['res.partner'].with_user(cls.admin)
        cls.record_no_su = cls.model_no_su.create({'name': 'Test Record'})

        cls.model = cls.model_no_su.sudo()
        cls.record = cls.record_no_su.sudo()

        cls.classPatch(BaseCursor, 'now', lambda cr: datetime.now())

        cls.IrAccessToken.search([]).unlink()

    def test_grant_access_to_record(self):
        with self.assertRaises(AccessError):  # Sudo environment required to grant access tokens
            self.record_no_su._grant_access_token('<module>.<action>')

        token = self.record._grant_access_token('<module>.<action>')
        self.assertTrue(token, 'An access token must be generated and returned')

        with self.assertRaises(AccessError):  # Sudo environment required to retrieve records
            self.model_no_su._get_sudo_record_from_access_token('<module>.<action>', token)

        record = self.model._get_sudo_record_from_access_token('<module>.<action>', token)
        self.assertEqual(record, self.record, 'The record must be found')

    def test_grant_access_to_record_with_manual_token(self):
        token = self.record._grant_access_token('<module>.<action>', _manual_token='123456789')
        self.assertEqual(token, '123456789', 'The raw access token must be returned')

        record = self.model._get_sudo_record_from_access_token('<module>.<action>', '123456789', record=self.record)
        self.assertEqual(record, self.record, 'The record must be found')

    @freeze_time('2026-01-01')
    def test_grant_access_to_record_with_expiration(self):
        token = self.record._grant_access_token('<module>.<action>', duration=timedelta(days=10))

        with freeze_time('2026-01-09'):
            record = self.model._get_sudo_record_from_access_token('<module>.<action>', token)
            self.assertEqual(record, self.record, 'Token must be valid')

        with freeze_time('2026-01-11'), self.assertRaises(AccessError):  # The token is invalid
            self.model._get_sudo_record_from_access_token('<module>.<action>', token)

    @freeze_time('2026-01-01')
    def test_grant_access_to_record_with_duration(self):
        token = self.record._grant_access_token('<module>.<action>', duration=timedelta(days=10))

        with freeze_time('2026-01-09'):
            record = self.model._get_sudo_record_from_access_token('<module>.<action>', token)
            self.assertEqual(record, self.record, 'Token must be valid')

        with freeze_time('2026-01-11'), self.assertRaises(AccessError):  # The token is invalid
            self.model._get_sudo_record_from_access_token('<module>.<action>', token)

    @freeze_time('2026-01-01')
    def test_grant_access_to_record_with_expiration_in_past(self):
        with self.assertRaises(ValidationError):
            self.record._grant_access_token('<module>.<action>', duration=timedelta(days=-1))

    def test_grant_access_to_record_with_owner(self):
        token = self.record._grant_access_token('<module>.<action>', owner=self.user_1)

        with self.assertRaises(AccessError):  # With user 2, the token is invalid
            self.model.with_user(self.user_2).sudo()._get_sudo_record_from_access_token('<module>.<action>', token)

        record = self.model.with_user(self.user_1).sudo()._get_sudo_record_from_access_token('<module>.<action>', token)
        self.assertEqual(record, self.record, 'Token is valid for the owner user_1')

    def test_grant_access_to_record_with_scope(self):
        token_read = self.record._grant_access_token('<module>.<action_A>')
        token_write = self.record._grant_access_token('<module>.<action_B>')

        with self.assertRaises(AccessError):  # Token incorrect for the scope
            self.model._get_sudo_record_from_access_token('<module>.<action_B>', token_read)
        with self.assertRaises(AccessError):  # Token incorrect for the scope
            self.model._get_sudo_record_from_access_token('<module>.<action_A>', token_write)

        record = self.model._get_sudo_record_from_access_token('<module>.<action_B>', token_write)
        self.assertTrue(record, self.record)
        record = self.model._get_sudo_record_from_access_token('<module>.<action_A>', token_read)
        self.assertTrue(record, self.record)

    def test_revoke_access_to_record(self):
        token = self.record._grant_access_token('<module>.<action>')
        record = self.model._get_sudo_record_from_access_token('<module>.<action>', token)
        self.assertEqual(record, self.record)

        with self.assertRaises(AccessError):  # Sudo environment required to revoke access tokens
            self.record_no_su._revoke_access_tokens('<module>.<action>')
        self.record._revoke_access_tokens('<module>.<action>')

        with self.assertRaises(AccessError):  # The token is invalid
            self.model._get_sudo_record_from_access_token('<module>.<action>', token)

    @freeze_time('2026-01-01')
    def test_ensure_database_integrity_expiration(self):
        token = self.record._grant_access_token('<module>.<action>', duration=timedelta(days=10))

        with freeze_time('2026-01-09'):
            record = self.model._get_sudo_record_from_access_token('<module>.<action>', token)
            self.assertEqual(record, self.record, 'Token must be valid')
            # Alter DB - Attempting to extend a token
            access_token = self.IrAccessToken.search([], limit=1)
            self.env.registry['base'].write(access_token, {'expiration': datetime(2026, 1, 20)})  # Bypass write override
            with self.assertRaises(AccessError):  # We detect a modification in the expiration
                self.model._get_sudo_record_from_access_token('<module>.<action>', token)

    def test_ensure_database_integrity_owner(self):
        token = self.record._grant_access_token('<module>.<action>', owner=self.user_1)
        record = self.model.with_user(self.user_1).sudo()._get_sudo_record_from_access_token('<module>.<action>', token)
        self.assertEqual(record, self.record, 'Token must be valid')
        # Alter DB - Attempting to change user
        access_token = self.IrAccessToken.search([], limit=1)
        self.env.registry['base'].write(access_token, {'owner_id': self.user_2})  # Bypass write override
        with self.assertRaises(AccessError):  # We detect a modification in the user
            self.model.with_user(self.user_1).sudo()._get_sudo_record_from_access_token('<module>.<action>', token)
        with self.assertRaises(AccessError):  # Token completly invalid (even if we use the updated user)
            self.model.with_user(self.user_2).sudo()._get_sudo_record_from_access_token('<module>.<action>', token)

    def test_ensure_database_integrity_scope(self):
        token = self.record._grant_access_token('<module>.<action_A>')
        record = self.model._get_sudo_record_from_access_token('<module>.<action_A>', token)
        self.assertEqual(record, self.record, 'Token must be valid')
        # Alter DB - Attempting to change scope
        access_token = self.IrAccessToken.search([], limit=1)
        self.env.registry['base'].write(access_token, {'scope': '<module>.<action_B>'})  # Bypass write override
        with self.assertRaises(AccessError):  # We detect a modification in the scope
            self.model._get_sudo_record_from_access_token('<module>.<action_A>', token)
        with self.assertRaises(AccessError):  # Token completly invalid (even if we use the updated scope)
            self.model._get_sudo_record_from_access_token('<module>.<action_B>', token)

    def test_revoke_concurrent_tokens(self):
        token_1 = self.record._grant_access_token('<module>.<action>')
        token_2 = self.record._grant_access_token('<module>.<action>')
        record = self.model._get_sudo_record_from_access_token('<module>.<action>', token_1)
        self.assertEqual(record, self.record, 'Token must be valid')
        record = self.model._get_sudo_record_from_access_token('<module>.<action>', token_2)
        self.assertEqual(record, self.record, 'Token must be valid')

        self.record._revoke_access_tokens('<module>.<action>')
        with self.assertRaises(AccessError):
            self.model._get_sudo_record_from_access_token('<module>.<action>', token_1)
        with self.assertRaises(AccessError):
            self.model._get_sudo_record_from_access_token('<module>.<action>', token_2)

    def test_revoke_concurrent_tokens_according_user(self):
        token_1 = self.record._grant_access_token('<module>.<action>', owner=self.user_1)
        token_2 = self.record._grant_access_token('<module>.<action>', owner=self.user_2)
        record = self.model.with_user(self.user_1).sudo()._get_sudo_record_from_access_token('<module>.<action>', token_1)
        self.assertEqual(record, self.record, 'Token must be valid')
        record = self.model.with_user(self.user_2).sudo()._get_sudo_record_from_access_token('<module>.<action>', token_2)
        self.assertEqual(record, self.record, 'Token must be valid')

        self.record._revoke_access_tokens('<module>.<action>', owners=self.user_1)
        with self.assertRaises(AccessError):
            self.model.with_user(self.user_1).sudo()._get_sudo_record_from_access_token('<module>.<action>', token_1)
        record = self.model.with_user(self.user_2).sudo()._get_sudo_record_from_access_token('<module>.<action>', token_2)
        self.assertEqual(record, self.record, 'Token must always be valid')

    @freeze_time('2026-01-01')
    def test_invalidate_concurrent_tokens_according_expiration(self):
        token_1 = self.record._grant_access_token('<module>.<action>', duration=timedelta(days=10))
        token_2 = self.record._grant_access_token('<module>.<action>', duration=timedelta(days=20))

        with freeze_time('2026-01-05'):
            record = self.model._get_sudo_record_from_access_token('<module>.<action>', token_1)
            self.assertEqual(record, self.record, 'Token must be valid')
            record = self.model._get_sudo_record_from_access_token('<module>.<action>', token_2)
            self.assertEqual(record, self.record, 'Token must be valid')

        with freeze_time('2026-01-15'):
            with self.assertRaises(AccessError):
                self.model._get_sudo_record_from_access_token('<module>.<action>', token_1)
            record = self.model._get_sudo_record_from_access_token('<module>.<action>', token_2)
            self.assertEqual(record, self.record, 'Token must be valid')

        with freeze_time('2026-01-25'):
            with self.assertRaises(AccessError):
                self.model._get_sudo_record_from_access_token('<module>.<action>', token_1)
            with self.assertRaises(AccessError):
                self.model._get_sudo_record_from_access_token('<module>.<action>', token_2)

    def test_retrieve_record_from_concurrent_token(self):
        token = self.record._grant_access_token('<module>.<action>')
        self.record._grant_access_token('<module>.<action>')
        record = self.model._get_sudo_record_from_access_token('<module>.<action>', token)
        self.assertEqual(record, self.record)

        # Using manual token
        # search domain does not use the access token ID, so filtering must be performed
        token = self.record._grant_access_token('<module>.<action>', _manual_token='123456789')
        self.record._grant_access_token('<module>.<action>', _manual_token='abcdefghi')
        record = self.model._get_sudo_record_from_access_token('<module>.<action>', token, record=self.record)
        self.assertEqual(record, self.record)
