import unittest,tempfile,pathlib
from sync import refresh,NINJA,STEAM,POB,record_history

def fixture(url):
    if url==NINJA+'leagues': return [{'id':'test-league','name':'Test League'}]
    if url.startswith(NINJA): return {'core':{'primary':'exalted','items':[{'id':'exalted','name':'Exalted Orb'},{'id':'divine','name':'Divine Orb'}]},'lines':[{'id':'divine','primaryValue':123}]}
    if url==STEAM: return {'appnews':{'appid':2694490,'newsitems':[{'gid':'123','feedname':'steam_community_announcements','title':'Test update','date':1700000000,'url':'https://store.steampowered.com/news/'},{'gid':'456','feedname':'external','title':'Ignore','date':1700000000,'url':'https://example.com/'}]}}
    if url==POB: return {'tag_name':'v-test','published_at':'2026-01-01','html_url':'https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases'}
    raise ValueError(url)
class SyncTests(unittest.TestCase):
    def test_success_and_preservation(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'snapshot.json'; a=refresh(fixture,p)
            self.assertEqual(a['sources']['market']['data']['rows'][0]['value'],123)
            self.assertEqual(len(a['sources']['news']['data']['rows']),1)
            self.assertEqual(a['sources']['pob']['data']['tag'],'v-test')
            def broken(url): raise OSError('offline')
            b=refresh(broken,p)
            for k in a['sources']:
                self.assertEqual(b['sources'][k]['data'],a['sources'][k]['data'])
                self.assertEqual(b['sources'][k]['lastSuccess'],a['sources'][k]['lastSuccess'])
                self.assertEqual(b['sources'][k]['status'],'error')
    def test_invalid_data(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'snapshot.json'; a=refresh(lambda u:{},p)
            self.assertTrue(all(x['status']=='error' and 'data' not in x for x in a['sources'].values()))
    def test_history_scope_and_retention(self):
        d={'sources':{'market':{'status':'ok','data':{'league':'A','unit':'ex','rows':[{'id':'divine','value':12}]}}}}
        record_history(d,'2026-12-08T00:00:00+00:00')
        record_history(d,'2026-12-16T00:00:00+00:00')
        self.assertEqual(len(d['marketHistory']['samples']),1)
        record_history(d,'2026-12-16T00:05:00+00:00')
        self.assertEqual(len(d['marketHistory']['samples']),1)
        record_history(d,'2026-12-16T01:00:00+00:00')
        self.assertEqual(len(d['marketHistory']['samples']),2)
        d['sources']['market']['status']='error'
        record_history(d,'2026-12-16T02:00:00+00:00')
        self.assertEqual(len(d['marketHistory']['samples']),2)
        d['sources']['market']['status']='ok'
        d['sources']['market']['data']['league']='B'
        record_history(d,'2026-12-16T03:00:00+00:00')
        self.assertEqual(len(d['marketHistory']['samples']),1)
        self.assertEqual(d['marketHistory']['scope'],['B','ex'])
if __name__=='__main__': unittest.main()
