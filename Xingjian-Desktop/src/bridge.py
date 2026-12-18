"""Line-delimited JSON over two private pipes, exclusively for the desktop app."""
from pathlib import Path
import datetime as dt
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from memory import Vault,encode
from archive_import import parse
from harvest import Harvester
from types import SimpleNamespace

class InputText:
    def __init__(self,text):
        if not isinstance(text,str):raise ValueError('请输入有效的 JSON')
        self.text=text
    def stat(self):return SimpleNamespace(st_size=len(self.text.encode('utf-8')))
    def read_text(self,encoding):return self.text.lstrip('\ufeff')

pending=None

def dispatch(vault,action,params):
    global pending
    if not isinstance(params,dict):
        raise ValueError('请求参数格式错误')
    if action in ('pick_status','pick_sources','pick_bind','pick_preview','pick_all','pick_more'):
        return Harvester(vault).run(action,params)
    if action=='list':
        with vault.connect() as con:
            con.execute('BEGIN')
            cards=vault.cards(con,True)
        return {'cards':cards,'generated':dt.datetime.now().isoformat(timespec='seconds')}
    if action=='preview':
        pending=None
        document=InputText(params.get('text'))
        obj=json.loads(document.read_text('utf8'))
        if isinstance(obj,dict) and obj.get('format')=='XINGJIAN_BACKUP':
            with vault.connect() as con:
                if con.execute('SELECT 1 FROM versions LIMIT 1').fetchone():
                    raise ValueError('这是一份完整备份，只能恢复到空资料库。要合并两份记录，请选择交接 JSON。')
            if not isinstance(obj.get('entries'),list):raise ValueError('备份内容格式不正确')
            pending=('recover',obj)
            return {'revisions':len(obj['entries'])}
        items=parse(document)
        result=vault.ingest(items,True)
        pending=('ingest',items)
        return result
    if action=='commit':
        if pending is None:raise ValueError('请先选择存档并预览')
        op,content=pending
        pending=None
        if op=='recover':return vault.recover(content)
        return vault.ingest(content)
    if action=='discard':
        pending=None
        return {}
    if action not in ('read','save','restore','archive','backup'):
        raise ValueError('不支持的操作')
    return getattr(vault,action)(**params)

def main():
    vault=Vault(Path(sys.argv[1]))
    for raw in sys.stdin.buffer:
        key=0
        try:
            msg=json.loads(raw)
            key=msg['id']
            if type(key) is not int or len(raw)>18000000:
                raise ValueError('消息格式或长度错误')
            result={'id':key,'result':dispatch(vault,msg['action'],msg.get('params',{}))}
        except ValueError as exc:
            result={'id':key,'error':str(exc)}
        except Exception:
            result={'id':key,'error':'读取或写入失败，请检查资料库权限和磁盘空间。'}
        sys.stdout.buffer.write((encode(result)+'\n').encode('utf-8'))
        sys.stdout.buffer.flush()

if __name__=='__main__':
    main()
