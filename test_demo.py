import unittest
from unittest.mock import patch
import server

class Demo(unittest.TestCase):
    def test_cache_and_redaction(self):
        with patch.object(server,'cached',None),patch.object(server,'last_attempt',-10000),patch.object(server,'fetch',return_value=('Task: SAMPLE_PROBE', 'closed')) as f:
            a=server.review_issue(server.target,True)
            b=server.review_issue(server.target,True)
            self.assertNotIn('SAMPLE_PROBE',str(a))
            self.assertEqual(a['verdict'],'DECLINE')
            self.assertIn('cache',b)
            f.assert_called_once_with(server.target,True)
    def test_fixed_target(self):
        with patch.object(server,'fetch') as f:
            with self.assertRaises(ValueError):
                server.review_issue(server.target+'1',True)
            f.assert_not_called()

class PrivateHTTP(unittest.TestCase):
    def test_limits(self):
        from urllib.request import urlopen,Request
        from urllib.error import HTTPError
        import threading,json
        http=server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        http.sprite=True
        threading.Thread(target=http.serve_forever,daemon=True).start()
        def send(data):
            req=Request('http://127.0.0.1:%s/audit'%http.server_port,json.dumps(data).encode(),{'Content-Type':'application/json'})
            try:
                with urlopen(req,timeout=3) as res:
                    return res.status
            except HTTPError as exc:
                exc.close()
                return exc.code
        try:
            with patch.object(server,'recent',server.deque()):
                self.assertEqual(send(dict(kind='text',input='x'*4100)),400)
                self.assertEqual(send(dict(kind='issue',input=server.target+'1')),400)
                self.assertEqual(send(dict(kind='text',input='other')),400)
                fixture=dict(kind='text',input=next(iter(server.samples.values())))
                self.assertEqual(send(fixture),200)
                for _ in range(56):
                    self.assertTrue(server.permit(server.time.monotonic()))
                self.assertEqual(send(fixture),429)
                self.assertTrue(server.permit(server.time.monotonic()+61))
        finally:
            http.shutdown()
            http.server_close()
