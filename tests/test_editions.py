import copy
import json
from pathlib import Path
import sys
import unittest
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import editions


class EditionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index=json.loads((ROOT/'data/snapshots/code-index.json').read_text())
        cls.data=json.loads((ROOT/'data/edition-notices.json').read_text())
        cls.report=editions.audit(cls.data,cls.index,editions.board_records(ROOT))

    def test_every_published_root_and_bic_title_page_accounted(self):
        self.assertEqual(self.report['titlePages'],26)
        self.assertEqual(self.report['catalogueCollections'],19)
        self.assertEqual(self.report['bicSubcodes'],7)

    def test_duplicate_or_missing_title_page_is_rejected(self):
        bad=copy.deepcopy(self.data)
        bad['pages'][-1]=bad['pages'][0]
        with self.assertRaisesRegex(ValueError,'duplicate or missing'):
            editions.validate(bad,self.index)

    def test_wrong_source_collection_is_rejected(self):
        bad=copy.deepcopy(self.data)
        bad['pages'][0]['sourceUrl']=bad['pages'][1]['sourceUrl']
        with self.assertRaisesRegex(ValueError,'does not match'):
            editions.validate(bad,self.index)

    def test_join_with_number_only_is_not_asserted_as_a_pair(self):
        housing=next(r for r in self.report['checks'] if r['scope']=='bic:housing')
        self.assertEqual(housing['number'],'0234-26')
        self.assertEqual(housing['boardFile'],'260623')
        self.assertIsNone(housing['fileAsPublished'])
        self.assertEqual(housing['match'],'number_only_no_file_printed')
        self.assertTrue(housing['effectiveDateMatch'])

    def test_rejects_wrong_existing_pair_in_title_notice(self):
        board=defaultdict(list)
        board['0235-25']=[('251080','2025-12-04',None)]
        observation={'number':'235-25','file':'250975'}
        self.assertEqual(editions.reconcile(observation,board)['match'],'different_file_for_number')

    def test_no_invented_dates_for_compound_archive_labels(self):
        self.assertEqual(editions.unambiguous_date('7/22/2024'),'2024-07-22')
        self.assertIsNone(editions.unambiguous_date('7/22/2024; operative 1/1/2025'))


if __name__=='__main__':
    unittest.main()
