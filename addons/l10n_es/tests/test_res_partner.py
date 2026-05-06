from odoo.tests import TransactionCase, tagged


@tagged("post_install_l10n", "post_install", "-at_install")
class TestL10nEs(TransactionCase):

    def setUp(self):
        super().setUp()

    def test_child_partner_has_no_vat(self):
        Partner = self.env["res.partner"]
        partner1, partner2 = Partner.create(
            [
                {"name": "parent1", "vat": "A1234567Y"},
                {"name": "parent2", "vat": "A1235567Y", "country_code": "ES"},
            ]
        )
        child1, child2 = Partner.create(
            [
                {"name": "child1", "parent_id": partner1.id},
                {"name": "child2", "parent_id": partner2.id},
            ]
        )

        self.assertFalse(child1.vat, "child partner should not have parent's vat")
        self.assertFalse(child2.vat, "child partner should not have parent's vat")
