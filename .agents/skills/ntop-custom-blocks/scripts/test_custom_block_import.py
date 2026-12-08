"""Offline import packaging checks. Run with python -B test_custom_block_import.py.

Fixtures preserve the observed two-call, three-version wing dependency shape.
Deep and branched fixtures check remapping only, not native API acceptance.
"""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).parent))
from custom_block_import import build_import_carrier, validate_carrier


def definition(name, version=(1, 0, 0), dependencies=None, calls=()):
    result = dict(name='user_func_' + name, displayname=name, description='',
                  namespaces=[], version=list(version),
                  inputs=[{'name': 'Value', 'type': 'real'}],
                  body=[{'id': 'out', 'func': 'multiply<real,real>',
                         'inputs': [], 'type': 'real'}], output={'id': 'out'})
    result['body'].extend({'id': 'call' + str(i), 'func': call, 'inputs': [],
                           'type': 'real'} for i, call in enumerate(calls))
    if dependencies is not None:
        result.update(imports=dependencies, cbRefs=list(range(len(dependencies))))
    return result


def call(name, version='1.0.0'):
    return f'user_func_{name}<real>[{version}]'


def wing_fixture():
    deps = [definition('edge', (1, 0, v)) for v in (3, 4, 5)]
    return definition('wing', dependencies=deps, calls=[call('edge', '1.0.5')] * 2)


META = dict(name='user_func_consumer', displayname='Consumer', description='',
            namespaces=[], version=[1, 0, 0])


class PackagingTests(unittest.TestCase):
    def carrier(self, source):
        before = copy.deepcopy(source)
        result = build_import_carrier(source, META)
        self.assertEqual(source, before, 'packaging must not mutate the source')
        self.assertTrue(validate_carrier(result))
        return result

    def test_standalone(self):
        c = self.carrier(definition('double'))
        self.assertEqual(c['cbRefs'], [0])
        self.assertEqual(len(c['imports']), 1)

    def test_wing_retains_distinct_versions_and_two_calls(self):
        c = self.carrier(wing_fixture())
        self.assertEqual(c['cbRefs'], [3])
        self.assertEqual([d['version'] for d in c['imports'][:3]],
                         [[1, 0, 3], [1, 0, 4], [1, 0, 5]])
        self.assertEqual(c['imports'][3]['cbRefs'], [0, 1, 2])
        self.assertEqual(sum(b['func'].startswith('user_func_')
                             for b in c['imports'][3]['body']), 2)

    def test_two_nested_branches_shift_all_descendant_refs(self):
        a = definition('a', dependencies=[definition('leaf_a')], calls=[call('leaf_a')])
        b = definition('b', dependencies=[definition('leaf_b')], calls=[call('leaf_b')])
        c = self.carrier(definition('root', dependencies=[a, b], calls=[call('a'), call('b')]))
        self.assertEqual([d['name'] for d in c['imports']],
                         ['user_func_leaf_a', 'user_func_a', 'user_func_leaf_b',
                          'user_func_b', 'user_func_root'])
        self.assertEqual(c['imports'][1]['cbRefs'], [0])
        self.assertEqual(c['imports'][3]['cbRefs'], [2])
        self.assertEqual(c['imports'][4]['cbRefs'], [1, 3])
        c['imports'][3]['cbRefs'] = [0]  # Original bug: valid index, wrong target.
        with self.assertRaisesRegex(ValueError, 'Invalid function'):
            validate_carrier(c)

    def test_existing_flat_scope_moves_after_prior_branch(self):
        prefix = definition('prefix', dependencies=[definition('extra')], calls=[call('extra')])
        leaf = definition('leaf')
        mid = definition('mid', calls=[call('leaf')])
        mid['cbRefs'] = [1]  # Refers to leaf in the shared original import table.
        c = self.carrier(definition('root', dependencies=[prefix, leaf, mid], calls=[call('mid')]))
        self.assertEqual(c['imports'][3]['cbRefs'], [2])
        self.assertEqual(c['imports'][4]['cbRefs'], [1, 2, 3])

    def test_deep_chain_in_second_branch(self):
        mid = definition('mid', dependencies=[definition('leaf')], calls=[call('leaf')])
        branch = definition('branch', dependencies=[mid], calls=[call('mid')])
        c = self.carrier(definition('root', dependencies=[definition('prefix'), branch],
                                    calls=[call('branch')]))
        self.assertEqual(c['imports'][2]['cbRefs'], [1])
        self.assertEqual(c['imports'][3]['cbRefs'], [2])
        self.assertEqual(c['imports'][4]['cbRefs'], [0, 3])

    def test_rejects_nested_carrier(self):
        c = self.carrier(wing_fixture())
        c['imports'][-1]['imports'] = []
        with self.assertRaisesRegex(ValueError, 'nested'):
            validate_carrier(c)

    def test_rejects_missing_or_wrong_version_reference(self):
        c = self.carrier(wing_fixture())
        for refs in ([], [0, 1]):  # 1.0.5 is present but no longer referenced.
            c['imports'][-1]['cbRefs'] = refs
            with self.assertRaisesRegex(ValueError, 'Invalid function'):
                validate_carrier(c)

    def test_rejects_bad_indices_before_remapping(self):
        for index in (-1, 3, True, '0'):
            source = wing_fixture()
            source['cbRefs'] = [index]
            with self.assertRaises(ValueError):
                build_import_carrier(source, META)

    def test_checks_custom_calls_in_input_defaults(self):
        c = self.carrier(definition('source'))
        c['imports'][0]['inputs'][0]['contents'] = {'func': call('missing')}
        with self.assertRaisesRegex(ValueError, 'Invalid function'):
            validate_carrier(c)


if __name__ == '__main__':
    unittest.main(verbosity=2)
