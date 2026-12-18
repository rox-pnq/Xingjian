import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.request import urlopen,Request,build_opener,ProxyHandler
from urllib.error import HTTPError

PLUGIN=Path(__file__).resolve().parents[1]/'plugins'/'xingjian'
sys.path.insert(0,str(PLUGIN))
from memory import Vault,validated,encode,FIELDS
from archive_import import parse
from editor import make_server
from xingjian import invoke

class MemoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='测试 星笺 ')
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.v=Vault(self.base)
        self.c=dict(title='进度',project='云间',kind='项目',body='场景完成 3/9\nAerial Stage',status='暂停',tags=['光照','Blender'])
    def test_versions(self):
        key=self.v.save(self.c)['id']
        self.assertTrue(self.v.save(self.c)['unchanged'])
        self.v.save(dict(self.c,body='光照修改'),key,1)
        self.assertEqual(self.v.read(key,1)['card']['body'],self.c['body'])
        self.assertEqual(self.v.read(key)['card']['version'],2)
        with self.assertRaisesRegex(ValueError,'冲突'):self.v.save(self.c,key,1)
        self.assertEqual(self.v.restore(key,2,1)['version'],3)
        self.assertEqual(self.v.read(key)['card']['body'],self.c['body'])
        self.v.archive(key,3,True)
        self.assertEqual(self.v.search()['total'],0)
        self.assertEqual(self.v.search(include_archived=True)['total'],1)
        self.assertNotIn('Aerial Stage',self.v.html.read_text(encoding='utf8'))
        with self.assertRaises(ValueError):self.v.save(self.c,key,4)
        self.v.archive(key,4,False)
        self.assertEqual(len(self.v.read(key)['history']),5)
    def test_checkpoint(self):
        result=invoke(self.v,'checkpoint',{'changes':[{'card':self.c},{'card':dict(self.c,title='日志',kind='日志')}]})
        self.assertEqual(result['saved'],2)
        key=result['results'][0]['id']
        with self.assertRaisesRegex(ValueError,'冲突'):
            self.v.checkpoint([{'card':dict(self.c,title='不能存入')},{'card':self.c,'id':key,'expected_version':2}])
        self.assertEqual(self.v.search()['total'],2)
        with self.assertRaises(ValueError): self.v.checkpoint([])
    def test_search(self):
        self.v.save(self.c)
        self.v.save(dict(title='渲染',body='Aerial and Cloud'))
        self.assertEqual(self.v.search('ＡＥＲＩＡＬ 光照',status='暂停')['total'],1)
        self.assertEqual(self.v.search('aerial',project='云')['total'],1)
        self.assertEqual(self.v.search('aerial',limit=1,offset=1)['total'],2)
        self.assertEqual(self.v.search('光照 不存在')['total'],0)
        self.assertEqual(self.v.overview('云')['focus'][0]['status'],'暂停')
        with self.assertRaises(ValueError):self.v.search(limit=-2)
    def test_concurrent(self):
        key=self.v.save(self.c)['id']
        barrier=threading.Barrier(5)
        def edit(n):
            barrier.wait()
            try:self.v.save(dict(self.c,body=str(n)),key,1);return 1
            except ValueError as e:self.assertIn('冲突',str(e));return 0
        with concurrent.futures.ThreadPoolExecutor(5) as ex:
            self.assertEqual(sum(ex.map(edit,range(5))),1)
        self.assertEqual(self.v.read(key)['card']['version'],2)
    def test_import(self):
        path=self.base/'archive.json'
        a=dict(format='LLM_CONTEXT_ARCHIVE',version='1.0',archive_date='2026-12-14',
               projects={'p':{'name':'小岛','status':'暂停','directory':'D:/Project','secret':'Do not save'}},
               conversation_history_compressed=[{'topic':'旧进度','summary':'核对帧数'}])
        path.write_text(encode(a),encoding='utf-8-sig')
        parsed=parse(path)
        self.assertEqual(self.v.ingest(parsed,True)['new'],2)
        self.assertEqual(self.v.search()['total'],0)
        self.v.ingest(parsed)
        key=self.v.overview()['focus'][0]['id']
        self.v.save(self.c,key,1)
        self.assertEqual(self.v.ingest(parse(path))['skipped'],2)
        self.assertEqual(self.v.read(key)['card']['title'],'进度')
        self.assertNotIn('Do not save',encode(self.v.backup()))
        with self.assertRaises(ValueError):self.v.ingest([('one',self.c),('two',{'title':'bad'})])
        self.assertEqual(self.v.search()['total'],2)
    def test_backup(self):
        key=self.v.save(self.c)['id']
        self.v.archive(key,1,True)
        b=self.v.backup()
        recovered=Vault(self.base/'restored')
        recovered.recover(b)
        self.assertEqual(b,recovered.backup())
        with self.assertRaises(ValueError):recovered.recover(b)
        b['entries'][1]['version']=4
        corrupt=Vault(self.base/'corrupt')
        with self.assertRaises(ValueError):corrupt.recover(b)
        self.assertEqual(corrupt.backup()['entries'],[])
    def test_inputs(self):
        for fields in (dict(body='api_key = sample_value'),dict(body='密码：示例'),dict(kind='bad'),
                       dict(title=''),dict(pinned='false'),dict(date='2026-99-99'),dict(body='a'*12001),
                       dict(tags=['x']*16),dict(source='token: 123456'),dict(project='test\nbad')):
            with self.assertRaises(ValueError):self.v.save(dict(self.c,**fields))
        with self.assertRaises(ValueError):invoke(self.v,'__dict__',{})
        with self.assertRaises(ValueError):invoke(self.v,'save',{'card':self.c,'path':'whatever'})
        self.v.save(dict(self.c,body='</script><script>alert("XJ")</script>'))
        page=self.v.html.read_text(encoding='utf8')
        self.assertNotIn('<script>alert("XJ")',page)
        self.assertIn(r'\u003c/script\u003e',page)
    def test_local_only(self):
        self.v.save(self.c)
        with make_server(self.v) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                root,secret=server.url.split('/#')
                opener=build_opener(ProxyHandler({}))
                home=opener.open(root,timeout=3).read().decode()
                self.assertNotIn('Aerial Stage',home)
                self.assertNotIn(secret,home)
                headers={'Content-Type':'application/json','Origin':root,'X-Xingjian':secret}
                def call(**extra):
                    r=Request(root+'/api',data=b'{"action":"list"}',headers={**headers,**extra})
                    return json.load(opener.open(r,timeout=3))
                self.assertEqual(call()['cards'][0]['title'],'进度')
                for mods in ({'Host':'invalid.test'},{'Origin':'https://invalid.test'},{'X-Xingjian':'bad'}):
                    with self.assertRaises(HTTPError) as e:call(**mods)
                    self.assertEqual(e.exception.code,403)
            finally:
                server.shutdown();thread.join(timeout=3)
    def test_windowless_editor(self):
        script="""import sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).parent))
import editor
def probe(vault,no_open=False):
    with editor.make_server(vault) as srv:
        (vault.root/'opened').write_text('ok')
editor.launch=probe
sys.stdout=sys.stderr=None
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name='__main__')
"""
        subprocess.run([sys.executable,'-I','-B','-c',script,str(PLUGIN/'xingjian.py'),'--vault',str(self.base),'edit'],timeout=8,check=True)
        self.assertEqual((self.base/'opened').read_text(),'ok')
    def test_stdio(self):
        msgs=[('initialize',{'protocolVersion':'2025-06-18'}),('notifications/initialized',{}),('tools/list',{}),
              ('tools/call',{'name':'save','arguments':{'card':self.c}}),
              ('tools/call',{'name':'search','arguments':{'query':'光照'}}),
              ('tools/call',{'name':'save','arguments':{}}),('ping',{})]
        inputs=[]
        for i,(method,params) in enumerate(msgs):
            msg=dict(jsonrpc='2.0',method=method,params=params)
            if i!=1:msg['id']=i
            inputs.append(encode(msg))
        p=subprocess.run([sys.executable,'-I','-B',str(PLUGIN/'xingjian.py'),'--vault',str(self.base),'mcp'],
            input='\n'.join(inputs)+'\n',text=True,encoding='utf8',capture_output=True,timeout=8,check=True)
        out={m['id']:m['result'] for m in map(json.loads,p.stdout.splitlines())}
        self.assertNotIn(1,out)
        self.assertEqual(out[0]['protocolVersion'],'2025-06-18')
        self.assertEqual(len(out[2]['tools']),8)
        self.assertFalse(out[3]['isError'])
        self.assertEqual(json.loads(out[4]['content'][0]['text'])['total'],1)
        self.assertTrue(out[5]['isError'])
        self.assertEqual(out[6],{})
if __name__=='__main__':unittest.main()
