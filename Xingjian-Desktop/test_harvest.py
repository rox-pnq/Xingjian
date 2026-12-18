"""Offline, artificial thread fixtures. No real Codex data is used."""
from pathlib import Path
from contextlib import closing
import json, sqlite3, sys, tempfile, unittest, socket
from unittest.mock import patch

BASE = Path(__file__).resolve().parent
sys.path[:0] = [str(BASE/'src'),str(BASE.parent/'Xingjian'/'plugins'/'xingjian')]
from harvest import Harvester, encode, atomic
from memory import Vault
ID = 'aaaaaaaa-1111-2222-3333-abababababab'
OTHER = 'bbbbbbbb-1111-2222-3333-abababababab'


def msg(text, role='assistant', phase='final_answer', minute=11):
    kind = 'output_text' if role=='assistant' else 'input_text'
    return encode(dict(timestamp=f'2026-10-10T01:{minute}:15Z',type='response_item',
        payload=dict(type='message',role=role,phase=phase,content=[dict(type=kind,text=text)])))+'\n'


def fixture(home):
    home.mkdir(parents=True,exist_ok=True)
    folder = home/'sessions'/'2026'/'10'/'10'
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/f'rollout-test-{ID}.jsonl'
    meta = encode(dict(type='session_meta',payload=dict(id=ID)))+'\n'
    atomic(path,meta + msg('不应记录环境内容','developer',None)+msg('请整理本周的星空观测数据','user',None)+
           msg('不应记录的中途细节','assistant','commentary')+
           msg('已完成观测数据的核对。发现了三个新星团。')+msg('请处理第二批星空数据','user',None))
    with closing(sqlite3.connect(home/'state_5.sqlite')) as c, c:
        c.execute('CREATE TABLE IF NOT EXISTS threads(id TEXT PRIMARY KEY,name,rollout_path,updated_at,archived,agent_path)')
        for k,ar in [(ID,0),(OTHER,1)]:
            c.execute('INSERT OR REPLACE INTO threads VALUES(?,?,?,?,?,NULL)',(k,'星空观测',str(path),1792000000,ar))
    return path


class Offline(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket.socket,'connect',side_effect=AssertionError('network'))
        p.start()
        self.addCleanup(p.stop)
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home=Path(temp.name)/'.codex'
        self.path=fixture(self.home)
        self.vault=Vault(self.home.parent/'vault')
        self.pick=Harvester(self.vault,self.home)
        self.source=dict(id=ID,project='星空观测')
        self.action('bind')

    def action(self,action):
        return self.pick.run('pick_'+action,self.source)

    def test_preview_and_increment(self):
        self.assertEqual(len(self.action('sources')['threads']),1)
        before=self.pick.config.read_bytes()
        self.assertEqual(self.action('preview')['new'],1)
        self.assertEqual(self.vault.overview()['count'],0)
        self.assertEqual(before,self.pick.config.read_bytes())
        with self.assertRaises(ValueError):self.action('more')
        first=self.action('all')
        self.assertEqual(first['new'],1)
        c=self.vault.read(first['last'])['card']
        self.assertNotIn('不应记录',c['body'])
        self.assertIn('观测数据',c['body'])
        self.assertEqual(self.action('all')['new'],0)
        self.assertEqual(self.action('more')['new'],0)
        raw=msg('第二批已完成核对，得到 24 条记录。',minute=12).encode()
        with self.path.open('ab') as f:f.write(raw[:-5])
        self.assertEqual(self.action('more')['new'],0)
        with self.path.open('ab') as f:f.write(raw[-5:])
        self.pick=Harvester(self.vault,self.home)
        extra=self.action('more')
        self.assertEqual(extra['new'],1)
        self.assertIn('请处理第二批',self.vault.read(extra['last'])['card']['body'])
        self.assertEqual(self.action('all')['skipped'],2)
        self.assertEqual(self.vault.overview()['count'],2)

    def test_archive_edit_replay(self):
        key=self.action('all')['last']
        self.vault.save(dict(title='手动校对',body='手工编辑后的内容'),id=key,expected_version=1)
        self.assertEqual(self.action('all')['new'],0)
        self.assertEqual(self.vault.read(key)['card']['body'],'手工编辑后的内容')
        self.vault.archive(key,2,True)
        self.assertEqual(self.action('all')['new'],0)
        self.assertEqual(self.vault.overview()['count'],0)
        self.assertEqual(len(self.vault.backup()['entries']),3)

    def test_do_not_record_sensitive_or_tools(self):
        with self.path.open('a',encoding='utf8') as f:
            f.write(msg('我的密码为 abcdef1234','user',None)+msg('不该保存这一轮内容',minute=14))
            f.write(msg('工具输出不应该写入','tool',None))
            f.write(msg('已完成测试。\n\x60\x60\x60js\n不记录代码块\n\x60\x60\x60\n注意检查结果。',minute=15))
        stat=self.action('all')
        self.assertEqual((stat['new'],stat['filtered']),(2,1))
        self.assertNotRegex(encode(self.vault.backup()),'不该保存|密码|工具输出|不记录代码块')

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):self.pick.run('pick_bind',dict(id=OTHER,project='测试'))
        with self.assertRaises(ValueError):self.pick.run('pick_all',dict(id=OTHER,project='测试'))
        self.action('all')
        original=self.path.read_text(encoding='utf8')
        atomic(self.path,original.replace(ID,OTHER))
        with self.assertRaises(ValueError):self.action('all')
        atomic(self.path,original.partition('\n')[0]+'\n')
        with self.assertRaises(ValueError):self.action('more')
        with closing(sqlite3.connect(self.home/'state_5.sqlite')) as db, db:
            db.execute('UPDATE threads SET rollout_path=?',(str(self.home.parent/self.path.name),))
        with self.assertRaises(ValueError):self.action('all')

    def test_interruption(self):
        with patch.object(self.vault,'ingest',side_effect=OSError()):
            with self.assertRaises(ValueError):self.action('all')
        self.assertFalse(self.action('status')['previous'])
        with patch('harvest.atomic',side_effect=OSError()):
            self.assertIn('warning',self.action('all'))
        self.assertEqual(self.action('all')['new'],0)
        self.assertTrue(self.action('status')['previous'])


if __name__=='__main__':
    fixture(BASE/'build'/'qa-harvest'/'.codex')
    unittest.main()
