import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import app


class AppTests(unittest.TestCase):
    def test_validacao(self):
        valid = {'inicio': '2025-01-01', 'fim': '2025-01-05', 'modalidade': '6', 'paginas': '2', 'cnpj': ''}
        self.assertEqual(app.validate(valid)['modalidade'], 6)
        for change in ({'inicio': '2025-02-30'}, {'fim': '2024-12-31'}, {'paginas': '11'}, {'cnpj': '123'}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                app.validate({**valid, **change})

    def test_paginacao_e_duplicatas(self):
        responses = [
            {'resultado': [{'idCompra': 'a'}, {'idCompra': 'a'}], 'totalRegistros': 3, 'totalPaginas': 2},
            {'resultado': [{'idCompra': 'b'}], 'totalRegistros': 3, 'totalPaginas': 2},
        ]
        with patch.object(app, 'fetch', side_effect=responses):
            rows, meta = app.collect_list('contratacoes', {}, 2)
        self.assertEqual([r['idCompra'] for r in rows], ['a', 'b'])
        self.assertEqual(meta['duplicatas_exatas'], 1)
        self.assertTrue(meta['completa'])

    def test_limite_nao_afirma_completude(self):
        with patch.object(app, 'fetch', return_value={'resultado': [{'idCompra': 'a'}], 'totalRegistros': 200, 'totalPaginas': 2}):
            _, meta = app.collect_list('contratacoes', {}, 1)
        self.assertFalse(meta['completa'])

    def test_detalhes_sao_amostrais_e_erro_aparece(self):
        rows = [{'idCompra': str(i)} for i in range(5)]
        with patch.object(app, 'fetch', side_effect=[RuntimeError('erro de teste')] + [{'resultado': []}] * 8) as call:
            details = app.collect_details(rows)
        self.assertEqual(call.call_count, 9)
        self.assertEqual(details['contratacao_id']['amostra_ids'], ['0', '1', '2'])
        self.assertEqual(details['contratacao_id']['sucessos'], 2)
        self.assertEqual(len(details['contratacao_id']['erros']), 1)


if __name__ == '__main__':
    unittest.main()
