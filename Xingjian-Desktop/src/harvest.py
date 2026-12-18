"""Read one selected Codex thread and extract short, reviewable local notes."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from contextlib import closing

from memory import SECRET, atomic, clean, encode, validated

THREAD = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')
SENSITIVE = re.compile(
    r'密码|秘钥|密钥|令牌|助记词|验证码|口令|身份证|银行卡|私钥|恢复码|'
    r'password|passwd|api[ _-]?key|access[ _-]?token|refresh[ _-]?token|'
    r'authorization|bearer\s|session[_-]?id\s*[:=]|private key|cookie\s*[:=]|'
    r'[\w.+-]+@[\w-]+\.[\w.-]+|(?<!\d)1[3-9]\d{9}(?!\d)|[A-Za-z0-9_+=-]{38,}', re.I)
RESULT = re.compile(r'已[经完成安装修保存验证实现导]|成功|完成|通过|修复|确认|解决|支持|可以|结果|失败|无法|需要|还需|未能|下一步|入口|注意|限制|建议|待办|决定|finished|verified|fixed|completed|failed|next step',re.I)
MAX_LINE = 12 * 1024 * 1024


def sensitive(s):
    return SECRET.search(s) or SENSITIVE.search(s)


def threads(home, only=None):
    # Index metadata only. Never enumerate the session tree.
    catalogs = [p for p in home.glob('state_*.sqlite') if re.fullmatch(r'state_\d+',p.stem)]
    if not catalogs:
        raise ValueError('找不到本机 Codex 会话索引。请在本机 Codex 中完成一次对话后再试。')
    catalog = max(catalogs,key=lambda p:int(p.stem[6:]))
    try:
        with closing(sqlite3.connect(catalog.as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
            db.execute('PRAGMA query_only=ON')
            cols = {r[1] for r in db.execute('PRAGMA table_info(threads)')}
            field = 'name' if 'name' in cols else 'NULL'
            sql = f'SELECT id,{field},rollout_path,updated_at FROM threads WHERE archived=0'
            if 'agent_path' in cols:
                sql += ' AND agent_path IS NULL'
            if only:
                sql += ' AND id=?'
            data = db.execute(sql+' ORDER BY updated_at DESC', (only,) if only else ()).fetchall()
    except sqlite3.Error:
        raise ValueError('暂时无法读取 Codex 会话索引，请稍后重试。') from None
    result = {}
    for key, name, path, stamp in data:
        if not THREAD.fullmatch(key or '') or not path:
            continue
        name = ' '.join((name or '').split())
        if not name or sensitive(name) or re.search(r'[\x00-\x1f\x7f]', name):
            name = '未命名会话 · '+key[-6:]
        result[key] = {'id':key,'name':name[:60],'path':path,
                       'updated':dt.datetime.fromtimestamp(stamp).strftime('%m-%d %H:%M')}
    return result


def local_path(home, info):
    raw = info['path']
    if os.name == 'nt':
        raw = raw.removeprefix('\\\\?\\')
        if not re.match(r'^[A-Za-z]:[\\/]',raw):
            raise ValueError('仅支持本机的 Codex 会话文件。')
    path = Path(raw)
    if not path.is_absolute() or not path.is_relative_to(home/'sessions'):
        raise ValueError('会话不在本地 Codex 会话目录内。')
    path = path.resolve()
    if (not path.is_relative_to((home/'sessions').resolve()) or not path.name.startswith('rollout-')
            or not path.name.endswith('-'+info['id']+'.jsonl') or not path.is_file()):
        raise ValueError('会话已移动或不可用，请重新选择会话。')
    return path


def phrases(text, question=False):
    if question and '## My request:' in text:
        text = text.split('## My request:',1)[1]
    if len(text)>64000 or text.lstrip().startswith(('<','{','[{"','# AGENTS.md','# Files')):
        return []
    text = re.sub(r'(?ms)^[ \t]*(?:\x60{3,}|~{3,}).*?(?:^[ \t]*(?:\x60{3,}|~{3,})[^\n]*\n?|\Z)',' ',text)
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)|<image\b.*?</image>',' ',text,flags=re.S)
    text = re.sub(r'\[([^\]\n]{1,100})\]\([^)\n]*\)',r'\1',text)
    text = re.sub(r'https?://\S+|[A-Za-z]:[\\/][^\s，。；]+',' ',text)
    choices = []
    for part in re.split(r'[\r\n。！？!?；]+|(?<=\.)\s+',text):
        s = ' '.join(re.sub(r'[*#\x60~>]','',part).strip(' \t•-·|，：:').split())
        if not 5<=len(s)<=450 or re.search(r'[{}<>|]|^\s*(?:import |const |def |function )',s):
            continue
        if sensitive(s) or re.search(r'[\x00-\x1f\x7f]',s):
            continue
        if re.fullmatch(r'(?:好的?[，, ]*)?(?:你)?继续(?:工作|吧)?|谢谢你.*|请继续.*',s):
            continue
        if not re.search(r'\w',s):
            continue
        rank = (2 if RESULT.search(s) else 0) + int(bool(re.search(r'\d',s)))
        if question:
            rank = int(bool(re.search('希望|需求|要求|帮我|我要|请|需要|不要|偏好|怎么|能否|如何',s)))
        choices.append((rank,len(choices),s if len(s)<=110 else s[:109]+'…'))
    chosen = sorted(choices,key=lambda x:(-x[0],x[1]))[:1 if question else 3]
    return list(dict.fromkeys(s for _,i,s in sorted(chosen,key=lambda x:x[1])))


def fragment(msg, role):
    kind = 'input_text' if role=='user' else 'output_text'
    return '\n'.join(x['text'] for x in msg.get('content',[]) if isinstance(x,dict)
                     and x.get('type')==kind and isinstance(x.get('text'),str))


def card_for(info, project, stamp, request, reply):
    try:
        moment = dt.datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone()
    except (ValueError,TypeError,AttributeError,OverflowError,OSError):
        return None
    if sensitive(request) or sensitive(reply):
        return None
    points = phrases(reply)
    if not points:
        return None
    topic = phrases(request,True)
    heading = (topic or points)[0]
    key = 'pick-'+hashlib.sha256((info['id']+'\0'+stamp+'\0'+reply).encode('utf-8')).hexdigest()[:32]
    body = (['需求 · '+topic[0]] if topic else [])+['要点 · '+s for s in points if s not in topic]
    card = validated(dict(project=project, kind='日志', status='待核实', pinned=False,
        title=moment.strftime('%H:%M')+' · '+heading[:34]+('…' if len(heading)>34 else ''),
        date=moment.date().isoformat(), tags=['本地拾星','Codex'],
        body='\n'.join(body), source='本地规则摘录 · '+info['name']+' · '+moment.strftime('%Y-%m-%d %H:%M:%S')))
    return key,card


def anchor(f, pos):
    f.seek(max(0,pos-256))
    return hashlib.sha256(f.read(min(256,pos))).hexdigest()


def scan(info, project, path, cursor):
    items, filtered = {}, 0
    with path.open('rb') as f:
        end = os.fstat(f.fileno()).st_size
        try:
            first = json.loads(f.readline(min(MAX_LINE,end)))
            if first.get('type')!='session_meta' or first['payload']['id']!=info['id']:
                raise ValueError()
        except (KeyError, TypeError, AttributeError, ValueError):
            raise ValueError('会话标识不匹配，已取消读取。') from None
        pos = f.tell()
        if cursor:
            offset = cursor.get('offset',0)
            if type(offset)!=int or not pos<=offset<=end or anchor(f,offset)!=cursor.get('anchor'):
                raise ValueError('会话文件已变化，请点「拾星」重新核对，已有卡片会自动跳过。')
            pos = offset
        f.seek(pos)
        request = ''
        while f.tell()<end:
            line = f.readline(min(MAX_LINE,end-f.tell()))
            if not line:
                break
            if not line.endswith(b'\n'):
                if len(line)<MAX_LINE:
                    break  # A writer is still appending the last record.
                while line and not line.endswith(b'\n') and f.tell()<end:
                    line = f.readline(min(MAX_LINE,end-f.tell()))
                filtered += 1
                continue
            if b'response_item' not in line[:350] or b'"message"' not in line[:450]:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                filtered += 1
                continue
            msg = row.get('payload') or {}
            if row.get('type')!='response_item' or msg.get('type')!='message':
                continue
            if msg.get('role')=='user':
                part = fragment(msg,'user')
                if part.strip() and not part.lstrip().startswith('<'):
                    request = part
            elif msg.get('role')=='assistant' and msg.get('phase')=='final_answer':
                reply = fragment(msg,'assistant')
                result = card_for(info, project, row.get('timestamp'), request, reply)
                if result:
                    items[result[0]] = result[1]
                else:
                    filtered += 1
                request = ''
                pos = f.tell()
        mark = {'offset':pos,'anchor':anchor(f,pos),'time':dt.datetime.now().strftime('%m-%d %H:%M')}
    return items, mark, filtered


class Harvester:
    def __init__(self,vault,home=None):
        self.vault = vault
        self.config = vault.root/'拾星设置.json'
        self.home = Path(home or Path.home()/'.codex').resolve()

    def run(self,action,params):
        try:
            return self._run(action,params)
        except (OSError,sqlite3.Error):
            raise ValueError('本机会话或资料库暂不可用，请确认目录可读写后重试。') from None

    def _run(self,action,params):
        config = {}
        if self.config.is_file():
            config = json.loads(self.config.read_text('utf-8-sig'))
        active = config.get('active')
        saved = config.setdefault('threads',{})
        if action=='pick_sources':
            options = threads(self.home)
            return {'active':active,'threads':[
                dict(id=k,name=v['name'],updated=v['updated'],project=saved.get(k,{}).get('project',''))
                for k,v in options.items()]}
        if action=='pick_bind':
            active = params.get('id')
            if not isinstance(active,str) or not THREAD.fullmatch(active):
                raise ValueError('请选择要整理的会话。')
        if not active:
            if action=='pick_status':
                return {}
            raise ValueError('请先选择一个 Codex 会话。')
        info = threads(self.home,active).get(active)
        if not info:
            raise ValueError('找不到绑定的会话，请重新选择。')
        state = saved.setdefault(active,{})
        if action=='pick_bind':
            config['active'] = active
            state['project'] = clean(params.get('project'),'项目',60)
            if sensitive(state['project']):
                raise ValueError('请换一个不含敏感内容的项目名。')
            atomic(self.config,encode(config))
        project = state.get('project') or info['name']
        cursor = state.get('cursor')
        status = dict(name=info['name'],id=active,project=project,previous=cursor and cursor['time'])
        if action in ('pick_status','pick_bind'):
            return status
        if params.get('id')!=active or params.get('project')!=project:
            raise ValueError('所选会话或项目已变更，请重新选择。')
        if action=='pick_more' and not cursor:
            raise ValueError('第一次请点「拾星」，以后就能只补新增内容。')
        items, mark, filtered = scan(info,project,local_path(self.home,info),
                                    cursor if action=='pick_more' else None)
        with self.vault.connect() as db:
            existing = {r[0] for r in db.execute("SELECT DISTINCT id FROM versions WHERE id LIKE 'pick-%'")}
        new = [(k,c) for k,c in items.items() if k not in existing]
        status.update(new=len(new),skipped=len(items)-len(new),filtered=filtered)
        if action=='pick_preview':
            status['sample'] = [c for _,c in new[-30:]][::-1]
            return status
        if action not in ('pick_all','pick_more'):
            raise ValueError('操作无效。')
        if new:
            result = self.vault.ingest(new)
            status['new'] = result['new']
            status['skipped'] += result['skipped']
            status['last'] = new[-1][0]
            if result.get('warning'):
                status['warning'] = result['warning']
        # Advance only after a successful transaction. Retrying after a failed
        # settings write is safe because the IDs also cover archived cards.
        if not cursor or cursor['offset']!=mark['offset'] or cursor['anchor']!=mark['anchor']:
            state['cursor'] = mark
            try:
                atomic(self.config,encode(config))
                status['previous'] = mark['time']
            except OSError:
                status['warning'] = '卡片已核对，但进度未保存。检查目录权限后再点拾星即可。'
        return status
