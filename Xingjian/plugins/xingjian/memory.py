"""Local versioned project cards. Runtime dependencies: Python 3.10+ stdlib."""
import contextlib
import datetime as dt
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import unicodedata
import uuid

HERE = Path(__file__).resolve().parent
KINDS = ('项目', '决定', '偏好', '资料', '日志')
STATUSES = ('进行中', '暂停', '已完成', '候选', '待核实', '记录')
FIELDS = ('title','body','project','kind','status','tags','pinned','date','source')
SECRET = re.compile(
    r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|(?:sk-[\w-]{18,}|gh[pousr]_\w{20,}|github_pat_\w{20,}|AKIA[A-Z0-9]{16})'
    r'|(?:bearer\s+[a-z0-9._~+/=-]{12,})|(?:api[_-]?key|token|password|passwd|密码|口令|密钥|access[_-]?key|secret|authorization)[\s"\x27]*[:=：]\s*["\x27]?\S+'
    r'|https?://[^/\s:@]+:[^/\s@]+@', re.I)

def today():
    return dt.date.today().isoformat()

def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(',',':'), allow_nan=False)

def template_html():
    read=lambda name:(HERE/name).read_text(encoding='utf-8')
    return (read('atlas.html').replace('/*XJ_STYLE*/',read('atlas.css'))
            .replace('/*XJ_SCRIPT*/',read('ui.js')+'\n'+read('sky.js')))

def atomic(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='xj-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)

def clean(value, label, size, multiline=False):
    if not isinstance(value, str) or not value.strip() or len(value)>size:
        raise ValueError(f'{label} 需要 1–{size} 个字符')
    value = value.strip()
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]' if multiline else r'[\x00-\x1f\x7f]',value):
        raise ValueError('字段中有控制字符')
    if SECRET.search(value):
        raise ValueError('检测到疑似凭据，请脱敏后重试')
    return value

def validated(data):
    if not isinstance(data,dict) or set(data)-set(FIELDS):
        raise ValueError('卡片格式或字段错误')
    card = dict(project='通用',kind='资料',status='记录',tags=[],pinned=False,date=today(),source='手动记录')
    card.update(data)
    for key,n in {'title':90,'project':60,'body':12000,'date':10,'source':140}.items():
        card[key]=clean(card.get(key),key,n,key=='body')
    if card['kind'] not in KINDS or card['status'] not in STATUSES:
        raise ValueError('类型或状态不在允许范围')
    if type(card['pinned']) is not bool or not isinstance(card['tags'],list) or len(card['tags'])>12:
        raise ValueError('置顶必须是布尔值，标签最多 12 个')
    card['tags']=list(dict.fromkeys(clean(t,'标签',32) for t in card['tags']))
    if dt.date.fromisoformat(card['date']).isoformat()!=card['date']:
        raise ValueError('日期格式应为 YYYY-MM-DD')
    return card

def normalized(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())

def score(card, terms):
    fields=[(normalized(s),w) for s,w in ((card['title'],9),(' '.join(card['tags']),6),
            (card['project'],5),(card['body'],2),(card['status']+' '+card['kind']+' '+card['date'],3))]
    total=0
    for term in terms:
        weight=max((w*(2 if s==term else 1) for s,w in fields if term in s),default=0)
        if not weight:
            return 0
        total+=weight
    return total or 1

def summary(card, length=165, terms=()):
    s=card['body']
    positions=[s.casefold().find(t) for t in terms]
    start=max(0,min((p for p in positions if p>=0),default=0)-40)
    return {**{k:card[k] for k in ('id','version','date','title','project','kind','status','archived','tags','pinned')},
            'excerpt':('…' if start else '')+s[start:start+length]+('…' if len(s)>start+length else '')}

def limit_int(v,low=1,high=2**31-1):
    if type(v) is not int or not low<=v<=high:
        raise ValueError(f'数字应在 {low}–{high} 之间')
    return v

def checked_id(key):
    if not isinstance(key,str) or not re.fullmatch('[a-z0-9-]{3,64}',key):
        raise ValueError('记忆编号无效')
    return key

class Vault:
    def __init__(self,root):
        self.root=Path(root).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.path=self.root/'memory.sqlite3'
        self.html=self.root/'星笺.html'
        self.editor=self.root/'编辑星笺.cmd'
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS versions(
              id TEXT NOT NULL, version INTEGER NOT NULL, stamp TEXT NOT NULL,
              archived INTEGER NOT NULL, payload TEXT NOT NULL,
              PRIMARY KEY(id,version));
            CREATE VIEW IF NOT EXISTS latest AS SELECT * FROM versions AS v
              WHERE version=(SELECT max(version) FROM versions WHERE id=v.id);
            """)

    @contextlib.contextmanager
    def connect(self,write=False):
        con=sqlite3.connect(self.path,timeout=15)
        con.row_factory=sqlite3.Row
        try:
            with con:
                if write:
                    con.execute('BEGIN IMMEDIATE')
                yield con
        finally:
            con.close()

    @staticmethod
    def unpack(row):
        return dict(json.loads(row['payload']),id=row['id'],version=row['version'],
                    updated=row['stamp'],archived=bool(row['archived']))

    def cards(self,db,include_archived=False):
        q='SELECT * FROM latest'+('' if include_archived else ' WHERE archived=0')
        return sorted((self.unpack(row) for row in db.execute(q)),
                      key=lambda c:(c['date'],c['updated'],c['id']),reverse=True)

    def overview(self,project=None):
        with self.connect() as db:
            rows=self.cards(db)
        if project:
            project=normalized(clean(project,'项目',60))
            rows=[c for c in rows if project in normalized(c['project']) or c['project']=='通用' and c['pinned']]
        chosen=[x for x in rows if x['pinned'] or x['kind']=='项目']
        return {'notice':'历史记录仅供参考，执行前核对实际进度。暂停事项等待明确指令。',
                'count':len(rows),'projects':sorted(set(c['project'] for c in rows))[:60],
                'focus':[summary(c,420) for c in chosen[:16]],'focus_count':len(chosen),
                'recent':[summary(c,125) for c in rows if c not in chosen][:4]}

    def search(self,query='',project='',kind='',status='',include_archived=False,limit=10,offset=0):
        limit_int(limit,1,50)
        limit_int(offset,0)
        if type(include_archived) is not bool or not isinstance(query,str) or len(query)>200:
            raise ValueError('查询格式错误')
        terms=normalized(query).split()
        project=normalized(project)
        with self.connect() as db:
            hits=[]
            for c in self.cards(db,include_archived):
                if project not in normalized(c['project']) or kind and kind!=c['kind'] or status and status!=c['status']:
                    continue
                points=score(c,terms)
                if points:
                    hits.append((points,c))
        hits.sort(key=lambda t:t[0],reverse=True)
        return {'total':len(hits),'results':[summary(c,180,terms) for _,c in hits[offset:offset+limit]]}

    def _get(self,db,key,version=None):
        checked_id(key)
        if version is None:
            row=db.execute('SELECT * FROM latest WHERE id=?',(key,)).fetchone()
        else:
            row=db.execute('SELECT * FROM versions WHERE id=? AND version=?',(key,limit_int(version))).fetchone()
        if not row:
            raise ValueError('未找到记忆或版本')
        return self.unpack(row)

    def read(self,id,version=None):
        with self.connect() as db:
            db.execute('BEGIN')
            card=self._get(db,id,version)
            hist=db.execute('SELECT version,stamp,archived FROM versions WHERE id=? ORDER BY version DESC LIMIT 40',(id,))
            return {'card':card,'history':[dict(x) for x in hist]}

    def _put(self,db,key,card,version,archived=False):
        stamp=dt.datetime.now(dt.timezone.utc).isoformat(timespec='microseconds')
        db.execute('INSERT INTO versions VALUES(?,?,?,?,?)',(checked_id(key),version,stamp,int(archived),encode(card)))
        return self._get(db,key)

    def _finish(self,info):
        try:
            self.atlas()
        except Exception as e:
            info['warning']='记忆已保存，但离线视图刷新失败。关闭占用文件后重新调用 atlas。'+type(e).__name__
        return info

    def save(self,card,id=None,expected_version=None):
        with self.connect(True) as db:
            result=self._save(db,card,id,expected_version)
        return self._finish(result)

    def checkpoint(self,changes):
        if not isinstance(changes,list) or not 1<=len(changes)<=12:
            raise ValueError('拾星每次需要 1–12 张记忆卡')
        with self.connect(True) as db:
            rows=[self._save(db,**change) for change in changes]
            if len(set(r['id'] for r in rows))!=len(rows):
                raise ValueError('同一批次重复操作同一张卡，全部未保存。')
        return self._finish({'saved':sum(not r.get('unchanged') for r in rows),'results':rows})

    def _save(self,db,card,id=None,expected_version=None):
        card=validated(card)
        if id is not None:
            old=self._check(db,id,expected_version)
            if old['archived']:
                raise ValueError('请先取消归档')
            if all(card[k]==old[k] for k in FIELDS):
                return dict(summary(old),unchanged=True)
            return summary(self._put(db,id,card,expected_version+1))
        if expected_version is not None:
            raise ValueError('新卡不能指定版本')
        for old in self.cards(db):
            if all(card[k]==old[k] for k in ('title','project','kind','date')):
                if all(card[k]==old[k] for k in FIELDS):
                    return dict(summary(old),unchanged=True)
                raise ValueError('同项目同日期已有同名卡，请读取后更新 '+old['id'])
        return summary(self._put(db,uuid.uuid4().hex[:16],card,1))

    def _check(self,db,key,expected):
        old=self._get(db,key)
        if limit_int(expected)!=old['version']:
            raise ValueError(f"版本冲突，当前 v{old['version']}。请重新读取再合并。")
        return old

    def archive(self,id,expected_version,archived):
        if type(archived) is not bool:
            raise ValueError('归档参数应为布尔值')
        with self.connect(True) as db:
            old=self._check(db,id,expected_version)
            if old['archived']==archived:
                return dict(summary(old),unchanged=True)
            new=self._put(db,id,{k:old[k] for k in FIELDS},expected_version+1,archived)
        return self._finish(summary(new))

    def restore(self,id,expected_version,version):
        with self.connect(True) as db:
            self._check(db,id,expected_version)
            old=self._get(db,id,version)
            new=self._put(db,id,{k:old[k] for k in FIELDS},expected_version+1,old['archived'])
        return self._finish(summary(new))

    def ingest(self,items,preview=False):
        created,skipped=[],[]
        with self.connect(True) as db:
            for key,card in items:
                checked_id(key)
                if db.execute('SELECT 1 FROM latest WHERE id=?',(key,)).fetchone():
                    skipped.append(key)
                    continue
                card=validated(card)
                created.append(card['title'])
                if not preview:
                    self._put(db,key,card,1)
        result={'preview':preview,'new':len(created),'skipped':len(skipped),'titles':created}
        return result if preview else self._finish(result)

    def atlas(self):
        with self.connect(True) as db:
            rows=self.cards(db)
            stamp=dt.datetime.now().isoformat(timespec='seconds')
            template=template_html()
            data=encode(dict(cards=rows,generated=stamp,live=False)).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
            atomic(self.html,template.replace('<!--XJ_DATA-->',data))
            sections=['# 星笺 · 当前记忆\n','本地只读导出 · '+stamp+' · 请通过星笺修改，导出文件会自动更新。']
            for c in rows:
                sections.extend(['\n## '+c['project']+' / '+c['title'],
                    f"\n{c['date']} · {c['kind']} · {c['status']} · {c['id']} · v{c['version']} · "+' / '.join(c['tags']),
                    '\n'+c['body'],'\n来源 · '+c['source']])
            atomic(self.root/'当前记忆.md','\n'.join(sections)+'\n')
        return {'html':str(self.html),'editor':str(self.editor) if self.editor.is_file() else None,
                'markdown':str(self.root/'当前记忆.md'),'count':len(rows),'generated':stamp}

    def backup(self):
        with self.connect() as db:
            db.execute('BEGIN')
            rows=[self.unpack(r) for r in db.execute('SELECT * FROM versions ORDER BY id,version')]
        return {'format':'XINGJIAN_BACKUP','version':1,'entries':rows}

    def recover(self,data):
        if data.get('format')!='XINGJIAN_BACKUP' or data.get('version')!=1 or not isinstance(data.get('entries'),list):
            raise ValueError('备份格式错误')
        with self.connect(True) as db:
            if db.execute('SELECT 1 FROM versions LIMIT 1').fetchone():
                raise ValueError('整库恢复仅适用于空库，以避免覆盖已有记录')
            counts={}
            for c in data['entries']:
                key=checked_id(c['id'])
                if limit_int(c['version'])!=counts.get(key,0)+1 or type(c['archived']) is not bool:
                    raise ValueError('版本不连续或归档标记错误')
                counts[key]=c['version']
                dt.datetime.fromisoformat(c['updated'])
                payload=validated({k:c[k] for k in FIELDS})
                db.execute('INSERT INTO versions VALUES(?,?,?,?,?)',(key,c['version'],c['updated'],int(c['archived']),encode(payload)))
        return self.atlas()
