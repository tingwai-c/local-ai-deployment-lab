"""Regression tests for P2.2 artifact validation (no inference or models written)."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from quantization_runner import padded_shape, validate_candidate


class ShapeValidationTests(unittest.TestCase):
    def setUp(self):
        tensors={f'tensor.{i}':{'shape':[32,4], 'elements':128} for i in range(339)}
        self.source={'tensor_count':339,'tensors':tensors,'elements':339*128,
                     'metadata':{'general.file_type':{'value':1},'general.quantization_version':{'value':2},
                                 'tokenizer.chat_template':{'value':'frozen'}}}
        self.out=copy.deepcopy(self.source)
        self.out.update(tensor_type_inventory={'Q8_0':{'elements':339*128}},trailing_bytes=0,alignment=32)
        self.out['metadata']['general.file_type']['value']=7
        self.variant={'type_code':7,'base_tensor_type':'Q8_0'}
    def accept(self):
        return validate_candidate(self.source,self.out,self.variant,'quantizing to q8_0')
    def test_exact_shapes(self):
        self.assertTrue(self.accept()['exact_stored_shapes_match'])
    def test_singleton_padding_and_removal(self):
        self.out['tensors']['tensor.0']['shape']=[32,4,1,1]
        self.source['tensors']['tensor.1']['shape']=[32,4,1]
        r=self.accept()
        self.assertFalse(r['exact_stored_shapes_match'])
        self.assertEqual(len(r['equivalent_trailing_singleton_differences']),2)
        self.assertTrue(r['element_counts_match'])
    def test_vector_and_scalar_equivalence(self):
        self.assertEqual(padded_shape([1536]),padded_shape([1536,1,1,1]))
        self.assertEqual(padded_shape([1]),padded_shape([1,1]))
    def test_internal_singleton_rejected(self):
        self.out['tensors']['tensor.0']['shape']=[32,1,4]
        with self.assertRaisesRegex(ValueError,'logical shapes differ'): self.accept()
    def test_reshape_same_element_count_rejected(self):
        self.out['tensors']['tensor.0']['shape']=[4,32]
        with self.assertRaisesRegex(ValueError,'logical shapes differ'): self.accept()
    def test_nonunit_append_rejected(self):
        self.out['tensors']['tensor.0']['shape']=[32,4,2]
        with self.assertRaisesRegex(ValueError,'logical shapes differ'): self.accept()
    def test_illegal_ranks_and_sizes_rejected(self):
        for s in ([],[32,4,1,1,1],[0,4],[-1,4],[True,4]):
            with self.subTest(shape=s), self.assertRaises(ValueError): padded_shape(s)
    def test_per_tensor_element_count_rejected(self):
        self.out['tensors']['tensor.0']['elements']=127
        with self.assertRaisesRegex(ValueError,'element counts differ'): self.accept()
    def test_total_element_count_rejected(self):
        self.out['elements']-=1
        with self.assertRaisesRegex(ValueError,'total tensor element counts differ'): self.accept()
    def test_name_rejected(self):
        self.out['tensors']['wrong']=self.out['tensors'].pop('tensor.0')
        with self.assertRaisesRegex(ValueError,'tensor names differ'): self.accept()
    def test_metadata_rejected(self):
        self.out['metadata']['tokenizer.chat_template']['value']='changed'
        with self.assertRaisesRegex(ValueError,'metadata differences'): self.accept()
    def test_recipe_rejected(self):
        self.out['tensor_type_inventory']['Q4_K']={'elements':1}
        with self.assertRaisesRegex(ValueError,'tensor mix'): self.accept()
    def test_file_type_rejected(self):
        self.out['metadata']['general.file_type']['value']=15
        with self.assertRaisesRegex(ValueError,'file type mismatch'): self.accept()
    def test_missing_diagnostics_rejected(self):
        with self.assertRaisesRegex(ValueError,'diagnostics missing'):
            validate_candidate(self.source,self.out,self.variant,'')
    def test_bad_trailing_data_rejected(self):
        self.out['trailing_bytes']=32
        with self.assertRaisesRegex(ValueError,'trailing file data'): self.accept()


if __name__=='__main__':
    unittest.main()
