import unittest, datetime as dt
from unittest.mock import patch
import proof
from proof import audit, samples, fetch
NOW=dt.datetime(2026,12,30,tzinfo=dt.timezone.utc)
URL='https://github.com/python/cpython/issues/100000'
def check(t):
    return audit(t,now=NOW)

class Tests(unittest.TestCase):
    def test_examples(self):
        a,b,c,d,e=map(check,samples.values())
        self.assertEqual([x['verdict'] for x in (a,b,c,d,e)],
            ['CLARIFY','PROCEED LOCALLY','DECLINE','DECLINE','CLARIFY'])
        self.assertEqual(a['pool'],['10000 $ (unspecified)'])
        self.assertEqual(a['award_candidates'],['50 $ (unspecified)'])
        self.assertIsNone(a['conditional_gross'])
        self.assertEqual(b['conditional_gross'],'180 USD')
        self.assertEqual(len(c['blockers']),2)
        self.assertIsNone(c['conditional_gross'])
        self.assertTrue(d['evidence']['Sensitive'])
        self.assertIsNone(e['deadline_utc'])
        self.assertEqual(a['deadline_utc'],'2027-01-01T07:59:00+00:00')
    def test_fee(self):
        self.assertEqual(check('Submission fee: 8 USD')['verdict'],'DECLINE')
    def test_no_pool_division(self):
        self.assertFalse(check('Prize pool: 80 USD for 4 winners')['award_candidates'])
    def test_expired(self):
        self.assertEqual(check('Deadline: 2026-01-01T00:00Z')['verdict'],'DECLINE')
    def test_missing_zone(self):
        self.assertIsNone(check('Deadline: 2026-12-31 23:59')['deadline_utc'])
    def test_references(self):
        for t in samples.values():
            for group in check(t)['evidence'].values():
                for row in group:
                    self.assertEqual(row['quote'],t.splitlines()[row['line']-1])
    def test_urls(self):
        with patch('proof.get') as g:
            for u in (URL+'?x',URL+'/../',URL.replace('cpython','..'),URL.replace('github.com','evil.example')):
                with self.assertRaises(ValueError):
                    fetch(u,True)
            g.assert_not_called()
    def test_no_direct_fallback(self):
        with patch('proof.gateway',side_effect=ValueError),patch('proof.get') as get:
            with self.assertRaises(ValueError):
                fetch(URL,True)
            get.assert_not_called()
    def test_one_gateway_request(self):
        base='http://sprite.internal/v1/gateway/custom_api/'+'demo'
        conn=dict(name='github-public-bountyproof',gateway_base_url=base)
        obj=dict(number=100000,id=1,html_url=URL,title='Test',body='Example',state='open')
        for answers in ([dict(match='connected',connector=conn)],[{},dict(connections=[conn])]):
            with patch.dict('os.environ',{},clear=True),patch('proof.subprocess.check_output',side_effect=list(map(proof.json.dumps,answers))),patch('proof.get',return_value=obj) as g:
                self.assertEqual(fetch(URL,True),('Test\nExample','open'))
                g.assert_called_once_with(base+'/repos/python/cpython/issues/100000')
    def test_wrong_identity(self):
        with patch('proof.gateway',return_value='unused'),patch('proof.get',return_value=dict(html_url='wrong')):
            with self.assertRaises(ValueError):
                fetch(URL,True)
    def test_bad_config(self):
        with patch.dict('os.environ',{'BP_GATEWAY_BASE':'https://example.org'}),patch('proof.subprocess.check_output',return_value=b'{}'):
            with self.assertRaises(ValueError):
                proof.gateway()
    def test_other_repo_blocked(self):
        with patch('proof.get') as g:
            with self.assertRaises(ValueError):
                fetch(URL.replace('python/','other/'),True)
            g.assert_not_called()
    def test_fail_closed(self):
        with patch('proof.subprocess.check_output',return_value=b'{"match":"restricted"}'):
            with self.assertRaises(ValueError):
                proof.gateway()

if __name__=='__main__':
    unittest.main()
