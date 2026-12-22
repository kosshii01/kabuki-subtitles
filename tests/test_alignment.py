import unittest
from kabuki_subtitles import alignment, ass, normalize
class TestAlignment(unittest.TestCase):
    def test_matched_and_missing(self):
        rows=[dict(id='1',speaker='A',original='今日は晴れ。',modern='今日は晴れ。',meaning='今日は晴天。'),
              dict(id='2',speaker='B',original='魚を買う。',modern='魚を買う。',meaning='')]
        data={'segments':[{'words':[{'word':'今日は','start':1,'end':2},{'word':'晴れ','start':2,'end':3}]}]}
        r=alignment(rows,data)
        self.assertEqual(r[0]['status'],'matched_draft')
        self.assertEqual((r[0]['start'],r[0]['end']),(1,3))
        self.assertEqual(r[1]['status'],'unmatched')
        self.assertIn('今日は晴天。',ass(r,'dual'))
        self.assertNotIn('魚を買う。',ass(r,'modern'))
    def test_normalization(self):
        self.assertEqual(normalize('カナ、Ａ１！'),'かなa1')
    def test_reject_long(self):
        row=dict(id='1',speaker='A',original='春夏秋冬',modern='春夏秋冬',meaning='')
        data={'segments':[{'words':[{'word':'春夏','start':1,'end':2},{'word':'秋冬','start':30,'end':31}]}]}
        self.assertEqual(alignment([row],data)[0]['status'],'long_span')
if __name__=='__main__': unittest.main()
