"""Exercise native skill discovery and MCP calls in an ephemeral thread. No model turn."""
from pathlib import Path
import json,os,subprocess,shutil,threading,sys
sys.stdout.reconfigure(encoding='utf-8')
exe=shutil.which('codex')
p=subprocess.Popen([exe,'app-server','--stdio'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding='utf8')
timeout=threading.Timer(55,p.kill)
timeout.start()
n=0
def send(msg):
    print(json.dumps(msg),file=p.stdin,flush=True)
def req(method,params):
    global n
    n+=1
    send(dict(jsonrpc='2.0',id=n,method=method,params=params))
    for line in p.stdout:
        msg=json.loads(line)
        if msg.get('id')==n and 'method' not in msg:
            if 'error' in msg:raise RuntimeError(method+' '+str(msg['error'])[:400])
            return msg['result']
    raise RuntimeError('Codex did not respond to '+method)
try:
    req('initialize',{'clientInfo':{'name':'xingjian_check','version':'1.0.0'},'capabilities':{'experimentalApi':True}})
    send({'method':'initialized'})
    cwd=str(Path.cwd())
    skills=req('skills/list',{'cwds':[cwd],'forceReload':True})
    matches=[s for section in skills['data'] for s in section['skills'] if 'xingjian' in s['name']]
    print('skills',[(s['name'],s['enabled']) for s in matches],flush=True)
    thread=req('thread/start',{'cwd':cwd,'ephemeral':True,'approvalPolicy':'never','sandbox':'read-only'})
    tid=thread['thread']['id']
    info=req('mcpServerStatus/list',{'threadId':tid,'serverName':'xingjian'})
    print('tools',[(m['name'],list(m['tools'])) for m in info['data'] if m['name']=='xingjian'],flush=True)
    def call(name,args):
        result=req('mcpServer/tool/call',dict(threadId=tid,server='xingjian',tool=name,arguments=args))
        if result.get('isError'): raise RuntimeError(result['content'][0]['text'][:200])
        return json.loads(result['content'][0]['text'])
    overview=call('overview',{})
    print('cards',overview['count'],'focus',[(c['title'],c['status']) for c in overview['focus']])
    hits=call('search',{'query':'渲染','limit':3})
    if hits['results']:
        card=call('read',{'id':hits['results'][0]['id']})['card']
        print('search/read',card['title'],card['version'])
    assert matches and matches[0]['enabled']
    assert any(len(m['tools'])==8 for m in info['data'] if m['name']=='xingjian')
finally:
    timeout.cancel()
    p.stdin.close()
    try:p.wait(4)
    except subprocess.TimeoutExpired:p.kill();p.wait()
