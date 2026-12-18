"""Build x64 desktop app with the .NET Framework compiler already included in Windows."""
from pathlib import Path
import zipfile
import os
import hashlib
import shutil
import subprocess
import sys

base=Path(__file__).resolve().parent
os.chdir(base)
build=base/'build'
app=base/'app'
core=app/'core'
src=base/'src'
plug=base.parent/'Xingjian'/'plugins'/'xingjian'
csc=Path(os.environ['WINDIR'])/'Microsoft.NET'/'Framework64'/'v4.0.30319'/'csc.exe'
for folder in [app,core,app/'runtime',app/'ui',build]:
    folder.mkdir(exist_ok=True)
def package(file,sha):
    path=build/file
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha.lower():raise ValueError('SHA-256 mismatch '+file)
    return zipfile.ZipFile(path)
def output(path,data):
    if not path.exists() or path.read_bytes()!=data:path.write_bytes(data)
def read(name):return (plug/name).read_text(encoding='utf-8')
with package('webview2.zip','f13e5564de93c0d35064a6e3a65eb4fd501256cb394d00a52229eb4d446722db') as w:
    for lib in ('lib/net462/Microsoft.Web.WebView2.Core.dll','lib/net462/Microsoft.Web.WebView2.WinForms.dll','build/native/x64/WebView2Loader.dll'):
        output(app/Path(lib).name,w.read(lib))
    for name in ('LICENSE.txt','NOTICE.txt'):output(app/('WebView2-'+name),w.read(name))
with package('python.zip','76f238f606250c87c6beac75dccd35ee99070a13490555936abb6cb64ecce3d0') as p:
    for n in p.namelist():
        if Path(n).name!=n:raise ValueError(n)
        output(app/'runtime'/n,p.read(n))
for n in ('memory.py','atlas.css','atlas.html','ui.js','sky.js','archive_import.py'):
    output(core/n,(plug/n).read_bytes())
output(core/'bridge.py',(src/'bridge.py').read_bytes())
output(core/'harvest.py',(src/'harvest.py').read_bytes())
def swap(text,start,end,value):
    i=text.index(start)
    j=text.index(end,i)
    return text[:i]+value+'\n'+text[j:]
js=read('ui.js')
js=swap(js,'const live=state.live','const colors=',(src/'desktop.js').read_text(encoding='utf8'))
js=swap(js,'function download(name,content){\n  const link','function error(e)',"""$('help').onclick=$('mode').onclick=desktopHelp;""")
sky=read('sky.js').split('if(live)reload()')[0]+'boot();'
combined=js+'\n'+(src/'harvest.js').read_text(encoding='utf8')+'\n'+sky
baseHtml=read('atlas.html').replace('<!--XJ_DATA-->','{"live":true,"cards":[]}').replace("connect-src 'self'","connect-src 'none'")
baseHtml=baseHtml.replace('<button id="help"',"""<button id="widget" class="square" data-icon="orbit" aria-label="桌面挂件" title="桌面挂件"></button>
<button id="help" """)
baseHtml=baseHtml.replace('</header>', '</header>\n'+(src/'harvest.html').read_text(encoding='utf8'))
css=read('atlas.css')+(src/'harvest.css').read_text(encoding='utf8')+"""
#widget.lit{color:#b8adff;background:#9588ff20;border-color:#b8adff55}
@media(max-width:1170px){.desktop #mode{display:none}}
@media(max-width:940px){.desktop .brand small,.desktop .brand strong{display:none}}
@media(max-width:680px){.desktop .brand strong{display:block}}
#modalBody h3{margin-top:24px}
#modalBody .row button{padding:9px 12px}
"""
assert 'fetch(' not in combined and 'sessionStorage' not in combined
output(app/'ui'/'index.html',baseHtml.replace('/*XJ_STYLE*/',css).replace('/*XJ_SCRIPT*/',combined).encode('utf8'))
output(build/'desktop.js',combined.encode('utf8'))
if shutil.which('node'):subprocess.run(['node','--check',str(build/'desktop.js')],check=True)
def compile_cs(*args):
    flags=[str(arg)[:1]+str(arg)[1:].replace('/','\\') for arg in args]
    subprocess.run([str(csc),'/nologo','/utf8output','/optimize+','/codepage:65001','/platform:x64','/r:System.Drawing.dll',*flags],check=True)
compile_cs('/out:build/DrawIcon.exe','/define:MAKE_ICON','src/Art.cs')
subprocess.run([str(build/'DrawIcon.exe'),'build/planet.ico'],check=True)
compile_cs('/target:winexe','/out:app/星笺.exe','/win32icon:build/planet.ico',
           '/r:System.Windows.Forms.dll','/r:System.Web.Extensions.dll',
           '/r:app/Microsoft.Web.WebView2.Core.dll','/r:app/Microsoft.Web.WebView2.WinForms.dll',
           *sorted(src.glob('*.cs')))
if (base/'使用说明.txt').is_file():output(app/'使用说明.txt',(base/'使用说明.txt').read_bytes())
if '--bind' in sys.argv:
    vault=base.parent/'Xingjian-Data'
    if not (vault/'memory.sqlite3').is_file():raise ValueError('Missing local vault')
    output(app/'资料库位置.txt',(str(vault)+'\n').encode('utf8'))
output(app/'Xingjian-LICENSE.txt',(base.parent/'LICENSE').read_bytes())
print('OK',app/'星笺.exe')
