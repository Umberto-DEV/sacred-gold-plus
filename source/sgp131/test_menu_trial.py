"""The comparison build must be isolated and fully attributable."""
import json
from pathlib import Path
import tempfile
import unittest

from sgp12.rom import sha
from . import menu_trial as trial


class TrialTests(unittest.TestCase):
    def test_trial_identity_is_independent_of_the_shipping_contract(self):
        self.assertNotEqual(trial.MANIFEST.name, 'game-1.3.5.json')
        self.assertEqual(trial.references()['IT']['sha256'],
                         '2f3fd4950027fbe0f12b3bbbf4210c03dbd8a8d223875b684062e202821574c8')

    def test_exact_input_and_canonical_selection(self):
        manifest = trial.references()
        self.assertEqual(set(manifest), {'EN','IT','ES','FR','DE'})
        with self.assertRaises(ValueError):
            trial.authenticate(b'other', manifest['IT'])
        self.assertEqual(trial.select(['motion','glyphs']), ('glyphs','motion'))
        for choices in ([], ['unknown'], ['glyphs','glyphs']):
            with self.subTest(choices=choices), self.assertRaises(ValueError):
                trial.select(choices)

    def test_layout_is_checked_before_writing(self):
        for changes in ([], [('x',0,b'')], [('x',0,b'0')], [('x',-1,b'!')],
                        [('x',3,b'!!')], [('x',1,b'!!'),('y',2,b'B')],
                        [('x',0,b'!'),('x',1,b'!')]):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                trial.ordered(b'0123',changes)

    def test_verify_each_change_and_every_gap(self):
        base = b'0123456789'
        changes = trial.ordered(base, [('b',7,b'B'),('a',2,b'AA')])
        target = trial.apply(base, changes)
        self.assertEqual(target,b'01AA456B89')
        self.assertEqual([x['changed_bytes'] for x in trial.readback(base,target,changes)], [2,1])
        for offset in range(len(base)):
            damaged = target[:offset]+b'!'+target[offset+1:]
            with self.assertRaises(ValueError):
                trial.readback(base,damaged,changes)

    def test_private_output_is_exclusive_and_bound_to_its_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'trial'
            receipt = {'targets':{'IT':{'sha256':sha(b'one')}}}
            trial.save(out,'IT',b'one',receipt)
            self.assertEqual(json.loads((out/'trial.json').read_text()), receipt)
            with self.assertRaises(FileExistsError):
                trial.save(out,'IT',b'two',receipt)
            self.assertEqual((out/'IT.nds').read_bytes(),b'one')
            with self.assertRaises(ValueError):
                trial.save(Path(tmp)/'other','IT',b'two',receipt)
            self.assertFalse((Path(tmp)/'other').exists())
