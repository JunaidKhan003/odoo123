from pprint import pformat

from odoo import Command, models
from odoo.tests import tagged
from odoo.tools import SQL, lazy, mute_logger, unique
from odoo.tools.constants import PREFETCH_MAX

from .common import _load_partners_set
from odoo.addons.base.tests.common import SavepointCaseWithUserDemo


@tagged('at_install', '-post_install')
class TestAPI(SavepointCaseWithUserDemo):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        _load_partners_set(cls)

    def assertIsRecordset(self, value, model):
        self.assertIsInstance(value, models.BaseModel)
        self.assertEqual(value._name, model)

    def assertIsRecord(self, value, model):
        self.assertIsRecordset(value, model)
        self.assertTrue(len(value) <= 1)

    def assertRecordsetIsNull(self, value, model):
        self.assertIsRecordset(value, model)
        self.assertFalse(value)

    @mute_logger('odoo.models')
    def test_search(self):
        partners = self.env['test_orm.partner'].search([('name', 'ilike', 'g'), ('id', 'in', self.partners.ids)])
        self.assertTrue(partners)
        self.assertIsRecordset(partners, 'test_orm.partner')

        for partner in partners:
            self.assertIsRecord(partner, 'test_orm.partner')

    @mute_logger('odoo.models')
    def test_search_offset(self):
        partners_offset = self.env['test_orm.partner'].search([('id', 'in', self.partners.ids)], offset=5)
        self.assertTrue(partners_offset)
        self.assertIsRecordset(partners_offset, 'test_orm.partner')

        partners_slice = self.env['test_orm.partner'].search([('id', 'in', self.partners.ids)])[5:]
        self.assertTrue(partners_slice)
        self.assertIsRecordset(partners_slice, 'test_orm.partner')

        for partner_offset, partner_slice in zip(partners_offset, partners_slice):
            self.assertEqual(partner_offset.id, partner_slice.id)

    @mute_logger('odoo.models')
    def test_search_limit(self):
        partners_limit = self.env['test_orm.partner'].search([('id', 'in', self.partners.ids)], limit=5)
        self.assertTrue(partners_limit)
        self.assertIsRecordset(partners_limit, 'test_orm.partner')

        partners_slice = self.env['test_orm.partner'].search([('id', 'in', self.partners.ids)])[:5]
        self.assertTrue(partners_slice)
        self.assertIsRecordset(partners_slice, 'test_orm.partner')

        for partner_limit, partner_slice in zip(partners_limit, partners_slice):
            self.assertEqual(partner_limit.id, partner_slice.id)

    @mute_logger('odoo.models')
    def test_search_offset_and_limit(self):
        partners_offset_limit = self.env['test_orm.partner'].search([('id', 'in', self.partners.ids)], offset=3, limit=7)
        self.assertTrue(partners_offset_limit)
        self.assertIsRecordset(partners_offset_limit, 'test_orm.partner')

        partners_slice = self.env['test_orm.partner'].search([('id', 'in', self.partners.ids)])[3:10]
        self.assertTrue(partners_slice)
        self.assertIsRecordset(partners_slice, 'test_orm.partner')

        for partner_offset_limit, partner_slice in zip(partners_offset_limit, partners_slice):
            self.assertEqual(partner_offset_limit.id, partner_slice.id)

    @mute_logger('odoo.models')
    def test_search_count(self):
        self.cr.execute(f"SELECT COUNT(*) FROM test_orm_partner WHERE active AND id in {tuple(self.partners.ids)}")

        sql_count = self.cr.fetchone()[0]
        self.assertTrue(sql_count)
        self.assertIsInstance(sql_count, int)

        search_count = self.env['test_orm.partner'].search_count([('id', 'in', self.partners.ids)])
        self.assertTrue(search_count)
        self.assertIsInstance(search_count, int)

        self.assertEqual(sql_count, search_count)

    @mute_logger('odoo.models')
    def test_recordset_immutability(self):
        partners = self.partners
        self.assertTrue(partners)

        ids = partners.ids

        partners.write({'active': False})

        # The recordset doesn't change.
        self.assertEqual(ids, partners.ids)

        # After a new search, the recordset changed.
        partners = self.env['test_orm.partner'].search([('id', 'in', self.partners.ids)])
        self.assertFalse(partners)

    @mute_logger('odoo.models')
    def test_relation_fields(self):
        partner = self.partners[0]

        self.assertIsRecord(partner, 'test_orm.partner')
        self.assertIsRecord(partner.country_id, 'test_orm.country')
        self.assertIsRecordset(partner.category_id, 'test_orm.partner.category')

        partner_fields = dict(self.partners._fields.items())

        self.assertEqual(partner_fields['parent_id'].type, 'many2one')
        self.assertIsRecord(partner.parent_id, partner_fields['parent_id'].comodel_name)

        self.assertEqual(partner_fields['child_ids'].type, 'one2many')
        self.assertIsRecordset(partner.child_ids, partner_fields['child_ids'].comodel_name)

        self.assertEqual(partner_fields['category_id'].type, 'many2many')
        self.assertIsRecordset(partner.category_id, partner_fields['category_id'].comodel_name)

    @mute_logger('odoo.models')
    def test_null_instances(self):
        partner = self.partners.filtered_domain([('parent_id', '=', False)])[0]
        self.assertEqual(len(partner), 1)
        self.assertIsRecord(partner, 'test_orm.partner')

        self.assertFalse(partner.parent_id)
        self.assertFalse(partner.parent_id.id)
        self.assertRecordsetIsNull(partner.parent_id, 'test_orm.partner')

        self.assertFalse(partner.parent_id.country_id)
        self.assertFalse(partner.parent_id.country_id.name)
        self.assertRecordsetIsNull(partner.parent_id.country_id, 'test_orm.country')

        self.assertFalse(partner.parent_id.category_id)
        self.assertFalse(partner.parent_id.category_id.name)
        self.assertIsRecordset(partner.parent_id.category_id, 'test_orm.partner.category')

    @mute_logger('odoo.models')
    def test_recordset_write(self):
        partners = self.partners
        self.assertTrue(partners)

        partners.write({'active': False})

        for partner in partners:
            self.assertFalse(partner.active)

    @mute_logger('odoo.models')
    def test_record_write(self):
        partners = self.partners
        self.assertTrue(partners)

        for partner in partners:
            partner.write({'active': False})

        for partner in partners:
            self.assertFalse(partner.active)

    @mute_logger('odoo.models')
    @mute_logger('odoo.addons.base.models.ir_model')
    def test_recordset_environment(self):
        partners = self.partners.filtered_domain([('name', 'ilike', 'j')])
        self.assertTrue(partners)

        # Partners and reachable records are attached to self.env
        self.assertEqual(partners.env, self.env)
        for record in (partners, partners[0], partners[0].country_id):
            self.assertEqual(record.env, self.env)
        for partner in partners:
            self.assertEqual(partner.env, self.env)

        # Create a new environment
        demo = self.env['res.users'].create({
            'name': 'test_environment_demo',
            'login': 'test_environment_demo',
            'password': 'test_environment_demo',
        })
        demo_env = self.env(user=demo)
        self.assertNotEqual(demo_env, self.env)

        # Partners and reachable records are still attached to self.env
        self.assertEqual(partners.env, self.env)
        for record in (partners, partners[0], partners[0].country_id):
            self.assertEqual(record.env, self.env)
        for partner in partners:
            self.assertEqual(partner.env, self.env)

        # Create record instances attached to demo_env
        demo_partners = partners.with_user(demo)
        self.assertEqual(demo_partners.env, demo_env)
        for x in (demo_partners, demo_partners[0], demo_partners[0].country_id):
            self.assertEqual(x.env, demo_env)
        for p in demo_partners:
            self.assertEqual(p.env, demo_env)

    @mute_logger('odoo.models')
    def test_record_cache_behavior(self):
        partner_ids = []
        data = {
            'partner One': ['Partner One - One', 'Partner One - Two'],
            'Partner Two': ['Partner Two - One'],
            'Partner Three': ['Partner Three - One'],
        }
        for p in data:
            partner_ids.append(self.env['test_orm.partner'].create({
                'name': p,
                'child_ids': [Command.create({'name': c}) for c in data[p]],
            }).id)

        partners = self.env['test_orm.partner'].search([('id', 'in', partner_ids)])
        partner1, partner2 = partners[0], partners[1]
        children1, children2 = partner1.child_ids, partner2.child_ids
        self.assertTrue(children1)
        self.assertTrue(children2)

        # Take a child contact
        child = children1[0]
        self.assertEqual(child.parent_id, partner1)
        self.assertIn(child, partner1.child_ids)
        self.assertNotIn(child, partner2.child_ids)

        # Fetch data in the cache
        for p in partners:
            # p.name, p.company_id.name, p.user_id.name, p.contact_address
            p.name, p.state_id.name, p.vat
        self.check_cache_consistency()

        # Change its parent
        child.write({'parent_id': partner2.id})
        self.check_cache_consistency()

        # Check recordsets
        self.assertEqual(child.parent_id, partner2)
        self.assertNotIn(child, partner1.child_ids)
        self.assertIn(child, partner2.child_ids)
        self.assertEqual(set(partner1.child_ids + child), set(children1))
        self.assertEqual(set(partner2.child_ids), set(children2 + child))
        self.check_cache_consistency()

        # Delete it
        child.unlink()
        self.check_cache_consistency()

        # Check recordsets
        self.assertEqual(set(partner1.child_ids), set(children1) - set([child]))
        self.assertEqual(set(partner2.child_ids), set(children2))
        self.check_cache_consistency()

        # Convert from the cache format to the write format
        partner = partner1
        partner.country_id, partner.child_ids
        data = partner._convert_to_write(partner._cache)
        self.assertEqual(data['country_id'], partner.country_id.id)
        self.assertEqual(data['child_ids'], [Command.set(partner.child_ids.ids)])

    def check_cache_consistency(self):
        env = self.env
        depends_context = env.registry.field_depends_context
        invalids = []

        def process(model, field, field_cache):
            # ignore new records and records to flush
            dirty_ids = env.transaction.field_dirty.get(field, ())
            ids = [id_ for id_ in field_cache if id_ and id_ not in dirty_ids]
            if not ids:
                return

            # select the column for the given ids
            query = models.Query(model)
            sql_id = query.table.id
            sql_field = query.table[field.name]
            if field.type == 'binary' and (
                model.env.context.get('bin_size') or model.env.context.get('bin_size_' + field.name)
            ):
                sql_field = SQL('pg_size_pretty(length(%s)::bigint)', sql_field)
            query.add_where(SQL("%s IN %s", sql_id, tuple(ids)))
            env.cr.execute(query.select(sql_id, sql_field))

            # compare returned values with corresponding values in cache
            for id_, value in env.cr.fetchall():
                cached = field_cache[id_]
                if value == cached or (not value and not cached):
                    continue
                invalids.append((model.browse((id_,)), field, {'cached': cached, 'fetched': value}))

        for field, field_cache in env.transaction.field_data.items():
            # check column fields only
            if not field.store or not field.column_type or field.translate or field.company_dependent:
                continue

            model = env[field.model_name]
            if field in depends_context:
                for context_keys, inner_cache in field_cache.items():
                    context = dict(zip(depends_context[field], context_keys))
                    if 'company' in context:
                        # the cache key 'company' actually comes from context
                        # key 'allowed_company_ids' (see property env.company
                        # and method env.cache_key())
                        context['allowed_company_ids'] = [context.pop('company')]
                    process(model.with_context(context), field, inner_cache)
            else:
                process(model, field, field_cache)

        if invalids:
            self.fail("Invalid cache: %s" % pformat(invalids))

    @mute_logger('odoo.models')
    def test_record_cache_prefetching(self):
        partners = self.partners
        self.assertGreater(len(partners), 1)

        # All the records in partners are ready for prefetching
        self.assertCountEqual(partners.ids, partners._prefetch_ids)

        # Reading ONE partner should fetch them ALL
        state = partners[0].state_id
        partner_ids_with_field = [partner.id for partner in partners if 'state_id' in partner._cache]
        self.assertCountEqual(partner_ids_with_field, partners.ids)

        # Partners' states are ready for prefetching
        state_ids = {
            partner._cache['state_id']
            for partner in partners
            if partner._cache['state_id'] is not None
        }

        self.assertGreater(len(state_ids), 1)
        self.assertEqual(state_ids, set(state._prefetch_ids))

        # Reading ONE partner country should fetch ALL partners' countries
        partners[0].state_id.name
        state_ids_with_field = [state.id for state in partners.state_id if 'name' in state._cache]
        self.assertCountEqual(state_ids_with_field, state_ids)

    @mute_logger('odoo.models')
    def test_prefetch_model(self):
        partners = self.partners
        self.assertGreater(len(partners), 5)

        prefetch_ids = partners._prefetch_ids
        self.assertTrue(prefetch_ids)
        self.assertIsInstance(prefetch_ids, tuple)

        # The recordset operations below use different prefetch sets
        partners_subset = partners.browse(partners.ids[:5])
        self.assertNotEqual(prefetch_ids, partners.browse()._prefetch_ids)
        self.assertNotEqual(prefetch_ids, partners_subset._prefetch_ids)

        # The recordset operations below share the prefetch set
        self.assertEqual(prefetch_ids, partners.browse(partners.ids)._prefetch_ids)
        self.assertEqual(prefetch_ids, partners.with_user(self.user_demo)._prefetch_ids)
        self.assertEqual(prefetch_ids, partners.with_context(active_test=False)._prefetch_ids)
        self.assertEqual(prefetch_ids, partners_subset.with_prefetch(prefetch_ids)._prefetch_ids)
        self.assertEqual(set(prefetch_ids), set(partners.filtered('country_id')._prefetch_ids))
        self.assertEqual(prefetch_ids, partners[0]._prefetch_ids)
        self.assertEqual(set(prefetch_ids), set(partners[:5]._prefetch_ids))

    @mute_logger('odoo.models')
    def test_prefetch_model_relational_fields(self):
        empty_relational_fields = {
            'name': 'Empty relational fields',
            'country_id': False,
            'user_ids': [],
            'category_id': [],
        }
        non_empty_relational_fields = {
            'name': 'Non-empty relational fields',
            'country_id': self.country_be.id,
            'user_ids': [Command.create({'name': 'FOO42'})],
            'category_id': [Command.link(self.partner_category.id)],
        }

        partners = self.env['test_orm.partner'].create([empty_relational_fields, non_empty_relational_fields])
        self.assertEqual(type(partners).country_id.type, 'many2one')
        self.assertEqual(type(partners).user_ids.type, 'one2many')
        self.assertEqual(type(partners).category_id.type, 'many2many')

        # Iteration and relational fields should use the same prefetch set
        for partner in partners:
            self.assertEqual(partner._prefetch_ids, partners._prefetch_ids)
            self.assertEqual(set(partner.country_id._prefetch_ids), set(partners.country_id._prefetch_ids))
            self.assertEqual(set(partner.user_ids._prefetch_ids), set(partners.user_ids._prefetch_ids))
            self.assertEqual(set(partner.category_id._prefetch_ids), set(partners.category_id._prefetch_ids))

    @mute_logger('odoo.models')
    def test_prefetch_model_operations(self):
        # Records concatenation, union, intersection, difference
        partners = self.partners
        prefetch_ids = partners._prefetch_ids
        part = partners.browse(partners.ids[:5])
        ners = partners.browse(partners.ids[5:])
        self.assertNotEqual(part._prefetch_ids, ners._prefetch_ids)

        self.assertEqual(set(prefetch_ids), set((partners & ners)._prefetch_ids))
        self.assertEqual(set(prefetch_ids), set((partners - ners)._prefetch_ids))

        # Those are not the same prefetch object, but they return the same ids
        self.assertNotEqual(prefetch_ids, (part + ners)._prefetch_ids)
        self.assertNotEqual(prefetch_ids, (part | ners)._prefetch_ids)
        self.assertEqual(set(prefetch_ids), set((part + ners)._prefetch_ids))
        self.assertEqual(set(prefetch_ids), set((part | ners)._prefetch_ids))

        # Combining concatenation and union with relational fields
        child_ids = partners.child_ids._ids
        self.assertEqual(set(child_ids), set(partners.child_ids._prefetch_ids))
        self.assertEqual(set(child_ids), set((part.child_ids + ners.child_ids)._prefetch_ids))
        self.assertEqual(set(child_ids), set((part.child_ids | ners.child_ids)._prefetch_ids))

        prefetch_ids = partners.child_ids._prefetch_ids
        children = [partner.child_ids[:1] for partner in partners]
        
        for child in children:
            self.assertEqual(set(prefetch_ids), set(child._prefetch_ids))

        self.assertEqual(set(prefetch_ids), set(partners.browse().concat(children)._prefetch_ids))
        self.assertEqual(set(prefetch_ids), set(partners.browse().union(children)._prefetch_ids))

    def test_prefetch_model_performance(self):
        # number of records, and number of children per record
        RECORDS = PREFETCH_MAX
        CHILDREN = 7

        country = self.env['test_orm.country'].create({'name': 'Belgium'}).id
        partners = self.env['test_orm.partner'].create([{
            'name': f'Partner {i}',
            'child_ids': [
                Command.create({'name': f'Child {i} {j}', 'country_id': country})
                for j in range(CHILDREN)],
        } for i in range(RECORDS)
        ])

        with self.subTest("Prefetch size"):
            # incremental concatenation/union should not cause a recursion error
            result = partners.browse()
            for partner in partners:
                result += partner.with_prefetch()
            main_size = RECORDS * 2  # current ids + prefetched ids
            self.assertEqual(len(list(result._prefetch_ids)), main_size)

            # get the children
            children = partners[0].child_ids
            main_size = RECORDS * CHILDREN  # total number of children
            self.assertEqual(len(list(children._prefetch_ids)), main_size)

            # union with all children
            children |= children.parent_id.child_ids
            main_size *= 2  # because PrefetchUnion has both prefetch and ids
            self.assertEqual(len(list(children._prefetch_ids)), main_size + CHILDREN)

            # now incrementally build
            result = partners.browse()
            for child in children:
                result += child
            self.assertEqual(len(list(result._prefetch_ids)), main_size + CHILDREN)

            # country of first child (harder case)
            result = partners.country_id.browse()
            for partner in partners[:11]:
                result += partner.child_ids[0].country_id
            main_size = RECORDS * CHILDREN + 11
            self.assertEqual(len(list(result._prefetch_ids)), main_size)

        # when building subsets of large recordsets, prefetch in priority the
        # records in the subset
        with self.subTest("Prefetch priority"):
            children = partners.child_ids.with_prefetch()

            records = children.filtered(lambda child: child.name.endswith('1'))
            records.invalidate_model(['name'])
            records.mapped('name')
            fetched_ids = records._fields['name']._get_all_cache_ids(records.env)
            self.assertEqual(set(fetched_ids), set(records._ids))

            records = children[500 : RECORDS + 500]
            records.invalidate_model(['name'])
            records.mapped('name')
            fetched_ids = records._fields['name']._get_all_cache_ids(records.env)
            self.assertEqual(set(fetched_ids), set(records._ids))

            records = children - children[500 : RECORDS + 500]
            records.invalidate_model(['name'])
            records.mapped('name')
            fetched_ids = records._fields['name']._get_all_cache_ids(records.env)
            self.assertEqual(set(fetched_ids), set(records._ids))

            records = self.env['test_orm.partner'].concat(partner.child_ids[0] for partner in partners)
            records.invalidate_model(['name'])
            records.mapped('name')
            fetched_ids = records._fields['name']._get_all_cache_ids(records.env)
            self.assertEqual(set(fetched_ids), set(records._ids))

    @mute_logger('odoo.models')
    def test_prefetch_read_compute(self):
        field = self.env['test_orm.partner']._fields['vat']
        self.assertTrue(field.compute and not field.store)

        partner_parent = self.partners.filtered_domain([('name', 'ilike', 'Amber & Forge')])
        partner_child = partner_parent.child_ids
        self.assertEqual(partner_parent.child_ids, partner_child)

        self.env.transaction.clear()
        partner_parent = partner_parent.with_prefetch()
        partner_parent.read(['vat'])
        self.assertIn('vat', partner_parent._cache)
        self.assertNotIn('vat', partner_child._cache)

        self.env.transaction.clear()
        partner_parent = partner_parent.with_prefetch()
        partner_parent.read(['child_ids', 'vat'])
        self.assertIn('vat', partner_parent._cache)
        self.assertNotIn('vat', partner_child._cache)

    def test_recordset_reversed(self):
        partners = self.partners
        self.assertGreater(len(partners), 1)

        # Check order
        self.assertEqual(list(reversed(partners)), list(reversed(list(partners))))

        first = next(iter(partners))
        self.assertEqual(first, partners[0])

        last = next(reversed(partners))
        self.assertEqual(last, partners[-1])

        # Check prefetching
        prefetch_ids = partners.ids
        reversed_ids = [partner.id for partner in reversed(partners)]

        self.assertEqual(list(first._prefetch_ids), prefetch_ids)
        self.assertEqual(list(last._prefetch_ids), reversed_ids)

        self.assertEqual(list(reversed(first._prefetch_ids)), reversed_ids)
        self.assertEqual(list(reversed(last._prefetch_ids)), prefetch_ids)

        # Check prefetching across many2one field
        self.assertTrue(partners.state_id.ids)

        prefetch_ids = list(unique(partners.state_id.ids))

        reversed_ids = list(unique(
            partner.state_id.id
            for partner in reversed(partners)
            if partner.state_id
        ))

        self.assertEqual(list(unique(first.state_id._prefetch_ids)), prefetch_ids)
        self.assertEqual(list(unique(last.state_id._prefetch_ids)), reversed_ids)

        self.assertEqual(list(unique(reversed(first.state_id._prefetch_ids))), reversed_ids)
        self.assertEqual(list(unique(reversed(last.state_id._prefetch_ids))), prefetch_ids)

        # Check prefetching across x2many field
        self.assertTrue(partners.child_ids.ids)

        prefetch_ids = partners.child_ids.ids
        reversed_ids = [
            child.id
            for partner in reversed(partners)
            for child in partner.child_ids
        ]

        self.assertEqual(list(first.child_ids._prefetch_ids), prefetch_ids)
        self.assertEqual(list(last.child_ids._prefetch_ids), reversed_ids)

        self.assertEqual(list(reversed(first.child_ids._prefetch_ids)), reversed_ids)
        self.assertEqual(list(reversed(last.child_ids._prefetch_ids)), prefetch_ids)

    @mute_logger('odoo.models')
    def test_ensure_one(self):
        partners = self.partners
        self.assertGreater(len(partners), 1)

        with self.assertRaises(ValueError):
            partners.ensure_one()

        partner = partners[0]
        self.assertEqual(len(partner), 1)
        self.assertEqual(partner.ensure_one(), partner)

        partner_null = self.env['test_orm.partner'].browse()
        self.assertEqual(len(partner_null), 0)

        with self.assertRaises(ValueError):
            partner_null.ensure_one()

    @mute_logger('odoo.models')
    def test_recordset_containment_check(self):
        partners = self.partners
        self.assertTrue(partners)

        partner = self.partners[0]
        self.assertTrue(partner)

        # Partners contains record (partner)
        self.assertTrue(partner in partners)

        # Partners doesn't contain record
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: ir\.ui\.menu.* in test_orm\.partner.*"):
            _ = self.env['ir.ui.menu'] in partners

        # Partners doesn't contain field
        with self.assertRaisesRegex(TypeError, r"unsupported operand types in: 42 in test_orm\.partner.*"):
            _ = 42 in partners

    @mute_logger('odoo.models')
    def test_recordset_containment_check_on_lazy(self):
        partners = lazy(lambda: self.partners)
        self.assertTrue(partners)

        partner = lazy(lambda: self.partners[0])
        self.assertTrue(partner)

        # Partners contains record (partner)
        self.assertTrue(partner in partners)

        # Partners doesn't contain record
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: ir\.ui\.menu.* in test_orm\.partner.*"):
            _ = lazy(lambda: self.env['ir.ui.menu']) in partners

        # Partners doesn't contain field
        with self.assertRaisesRegex(TypeError, r"unsupported operand types in: 42 in test_orm\.partner.*"):
            _ = lazy(lambda: 42) in partners

    @mute_logger('odoo.models')
    def test_recordset_set_operations(self):
        partners_a = self.partners.filtered_domain([('name', 'ilike', 'a')])
        self.assertTrue(partners_a)

        partners_b = self.partners.filtered_domain([('name', 'ilike', 'b')])
        self.assertTrue(partners_b)

        concat = partners_a + partners_b
        self.assertEqual(list(concat), list(partners_a) + list(partners_b))
        self.assertEqual(len(concat), len(partners_a) + len(partners_b))

        difference = partners_a - partners_b
        self.assertEqual(len(difference), len(set(difference)))
        self.assertEqual(set(difference), set(partners_a) - set(partners_b))
        self.assertLessEqual(difference, partners_a)

        intersection = partners_a & partners_b
        self.assertTrue(set(partners_a) & set(partners_b))
        self.assertEqual(len(intersection), len(set(intersection)))
        self.assertEqual(set(intersection), set(partners_a) & set(partners_b))
        self.assertLessEqual(intersection, partners_a)
        self.assertLessEqual(intersection, partners_b)

        union = partners_a | partners_b
        self.assertEqual(len(union), len(set(union)))
        self.assertEqual(set(union), set(partners_a) | set(partners_b))
        self.assertGreaterEqual(union, partners_a)
        self.assertGreaterEqual(union, partners_b)

        # Set operations do not work between different models.
        other_model = self.env['test_orm.country.state'].search([])
        self.assertNotEqual(partners_a._name, other_model._name)
        self.assertNotEqual(partners_a, other_model)

        with self.assertRaisesRegex(TypeError, r"unsupported operand types in: test_orm\.partner.* \+ 'string'"):
            _ = partners_a + 'string'
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* \+ test_orm\.country\.state.*"):
            _ = partners_a + other_model
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* - test_orm\.country\.state.*"):
            _ = partners_a - other_model
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* & test_orm\.country\.state.*"):
            _ = partners_a & other_model
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* \| test_orm\.country\.state.*"):
            _ = partners_a | other_model
        with self.assertRaises(TypeError):
            _ = partners_a < other_model
        with self.assertRaises(TypeError):
            _ = partners_a <= other_model
        with self.assertRaises(TypeError):
            _ = partners_a > other_model
        with self.assertRaises(TypeError):
            _ = partners_a >= other_model

    @mute_logger('odoo.models')
    def test_set_operations_on_lazy(self):
        partners_a = lazy(lambda: self.partners.filtered_domain([('name', 'ilike', 'a')]))
        self.assertTrue(partners_a)

        partners_b = lazy(lambda: self.partners.filtered_domain([('name', 'ilike', 'b')]))
        self.assertTrue(partners_b)

        concat = partners_a + partners_b
        self.assertEqual(list(concat), list(partners_a) + list(partners_b))
        self.assertEqual(len(concat), len(partners_a) + len(partners_b))

        difference = partners_a - partners_b
        self.assertEqual(len(difference), len(set(difference)))
        self.assertEqual(set(difference), set(partners_a) - set(partners_b))
        self.assertLessEqual(difference, partners_a)

        intersection = partners_a & partners_b
        self.assertTrue(set(partners_a) & set(partners_b))
        self.assertEqual(len(intersection), len(set(intersection)))
        self.assertEqual(set(intersection), set(partners_a) & set(partners_b))
        self.assertLessEqual(intersection, partners_a)
        self.assertLessEqual(intersection, partners_b)

        union = partners_a | partners_b
        self.assertEqual(len(union), len(set(union)))
        self.assertEqual(set(union), set(partners_a) | set(partners_b))
        self.assertGreaterEqual(union, partners_a)
        self.assertGreaterEqual(union, partners_b)

        # Set operations do not work between different models.
        other_model = lazy(lambda: self.env['test_orm.country.state'].search([]))
        self.assertNotEqual(partners_a._name, other_model._name)
        self.assertNotEqual(partners_a, other_model)

        with self.assertRaisesRegex(TypeError, r"unsupported operand types in: test_orm\.partner.* \+ 'string'"):
            _ = partners_a + 'string'
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* \+ test_orm\.country\.state.*"):
            _ = partners_a + other_model
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* - test_orm\.country\.state.*"):
            _ = partners_a - other_model
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* & test_orm\.country\.state.*"):
            _ = partners_a & other_model
        with self.assertRaisesRegex(TypeError, r"inconsistent models in: test_orm\.partner.* \| test_orm\.country\.state.*"):
            _ = partners_a | other_model
        with self.assertRaises(TypeError):
            _ = partners_a < other_model
        with self.assertRaises(TypeError):
            _ = partners_a <= other_model
        with self.assertRaises(TypeError):
            _ = partners_a > other_model
        with self.assertRaises(TypeError):
            _ = partners_a >= other_model

    @mute_logger('odoo.models')
    def test_recordset_filtered(self):
        partners = self.partners
        self.assertTrue(partners)

        # Filtered on a single field
        partners_filtered = partners.browse([p.id for p in partners if p.state_id])
        self.assertTrue(partners_filtered)
        self.assertLess(len(partners_filtered), len(partners))
        self.assertEqual(partners.filtered(lambda p: p.state_id), partners_filtered)
        self.assertEqual(partners.filtered('state_id'), partners_filtered)

        # Filtered on a sequence of fields
        partners_filtered = partners.browse([p.id for p in partners if p.parent_id.state_id])
        self.assertTrue(partners_filtered)
        self.assertLess(len(partners_filtered), len(partners))
        self.assertEqual(partners.filtered(lambda p: p.parent_id.state_id), partners_filtered)
        self.assertEqual(partners.filtered('parent_id.state_id'), partners_filtered)

    @mute_logger('odoo.models')
    def test_recordset_mapped(self):
        partners = self.partners

        parents = partners.browse()

        for partner in partners:
            parents |= partner.parent_id

        self.assertGreater(len(parents), 1)

        # Single field
        self.assertEqual(partners.parent_id, parents)
        self.assertEqual(partners.mapped(lambda p: p.parent_id), parents)
        self.assertEqual(partners.mapped('parent_id'), parents)

        # Sequence field
        self.assertEqual(partners.mapped(lambda p: p.parent_id.name), [p.parent_id.name for p in partners])
        self.assertEqual(partners.mapped('parent_id.name'), [p.name for p in parents])
        self.assertEqual(partners.parent_id.mapped('name'), [p.name for p in parents])

        # Empty field
        self.assertEqual(partners.mapped(''), partners)

    @mute_logger('odoo.models')
    def test_recordset_sorted(self):
        partners = self.partners
        self.assertGreater(len(partners), 1)

        # Sort by model order
        partners_shuffled = partners[len(partners) // 2:] + partners[:len(partners) // 2]
        self.assertNotEqual(partners_shuffled.ids, partners.ids)
        self.assertEqual(partners_shuffled.sorted().ids, partners.ids)

        # Sort by name, with a function or a field name
        by_name_ids = [p.id for p in sorted(partners, key=lambda p: p.name)]
        self.assertEqual(partners.sorted(lambda p: p.name).ids, by_name_ids)
        self.assertEqual(partners.sorted('name').ids, by_name_ids)

        # Sort by reverse name, with a field name
        by_reverse_name_ids = [p.id for p in sorted(partners, key=lambda p: p.name, reverse=True)]
        self.assertEqual(partners.sorted('name', reverse=True).ids, by_reverse_name_ids)

    def test_recordset_grouped(self):
        partners = self.partners
        partners[0].email = '@guest.com'
        partners[1].email = '@host.com'
        partners[2].email = '@guest.com'

        partners_grouped = partners.grouped('email')
        self.assertEqual(partners_grouped['@guest.com'].mapped('name'), ['Inner Works', 'AnalytIQ'])

        with self.assertQueries([]):
            _ = partners_grouped['@host.com'].name
