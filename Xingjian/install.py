"""Install the local marketplace with Codex CLI. No remote services or pip packages needed."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys

BASE=Path(__file__).resolve().parent
PLUGIN=BASE/'plugins'/'xingjian'
VERSION=json.loads((PLUGIN/'.codex-plugin/plugin.json').read_text(encoding='utf-8'))['version']
ID='xingjian@xingjian-local'

def write_json(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def cli(*args):
    run=subprocess.run([shutil.which('codex'),*args,'--json'],stdout=subprocess.PIPE,encoding='utf-8',check=True)
    return json.loads(run.stdout)

def setup(vault):
    if sys.version_info<(3,10): sys.exit('需要 Python 3.10 或更新版本')
    if not shutil.which('codex'): sys.exit('未找到 codex 命令，请先安装 Codex CLI。')
    if vault.is_relative_to(BASE):
        sys.exit('资料库必须放在插件源码目录之外。')
    home=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex').resolve()
    os.environ['CODEX_HOME']=str(home)
    cache=home/'plugins'/'cache'/'xingjian-local'/'xingjian'/VERSION
    exe=str(Path(sys.executable).resolve())
    entry=cache/'xingjian.py'
    data={'mcpServers':{'xingjian':{'command':exe,'args':['-I','-B',str(entry),'mcp']}}}
    write_json(PLUGIN/'.mcp.json',data)
    write_json(PLUGIN/'settings.json',{'vault':str(vault)})
    market=cli('plugin','marketplace','add',str(BASE))
    if market['marketplaceName']!='xingjian-local' or Path(market['installedRoot']).resolve()!=BASE:
        sys.exit('已有同名市场且路径不同，已停止。')
    result=cli('plugin','add',ID)
    actual=Path(result['installedPath']).resolve()
    if actual!=cache or not entry.exists():
        sys.exit('此版本的 Codex 缓存路径不同，请检查 '+str(actual))
    for f in PLUGIN.rglob('*'):
        if f.is_file() and '__pycache__' not in f.parts and f.suffix!='.pyc':
            dst=actual/f.relative_to(PLUGIN)
            if not dst.is_file() or dst.read_bytes()!=f.read_bytes():
                sys.exit('安装缓存未更新，请提高插件版本后重新安装。文件 '+f.name)
    installed=cli('plugin','list','--marketplace','xingjian-local')['installed']
    if not any(p['pluginId']==ID and p['enabled'] for p in installed):
        sys.exit('插件未启用，请在 Codex 的插件管理页检查星笺。')
    tool=cli('mcp','get','xingjian')
    if not tool['enabled'] or tool['transport']['args']!=data['mcpServers']['xingjian']['args']:
        sys.exit('MCP 入口与预期不符，请检查是否存在同名服务。')
    vault.mkdir(exist_ok=True,parents=True)
    if os.name=='nt':
        exe_gui=Path(exe).with_name('pythonw.exe')
        gui=str(exe_gui) if exe_gui.is_file() else exe
        def quote(p):
            return '"'+str(p).replace('%','%%')+'"'
        launch='@echo off\r\nsetlocal DisableDelayedExpansion\r\nchcp 65001 >nul\r\nstart "" '+quote(gui)+' -I -B '+quote(entry)+' edit\r\n'
        (vault/'编辑星笺.cmd').write_bytes(launch.encode('utf-8'))
    subprocess.run([exe,'-I','-B',str(entry),'atlas'],check=True)
    print(f'已启用 {ID} v{VERSION}。新会话中可说“用星笺恢复项目进度”。')

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser()
    ap.add_argument('--vault',type=Path,default=BASE.parent/'Xingjian-Data')
    setup(ap.parse_args().vault.resolve())
