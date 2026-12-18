"""Build a per-user MSI and a clean portable app with 64-bit Python 3.12."""
from pathlib import Path
import sys,os,ctypes,uuid,hashlib,zipfile,re,shutil,tempfile
import msilib as m
from msilib import schema,sequence
root=Path(__file__).resolve().parent
os.chdir(root)
sys.stdout.reconfigure(encoding='utf-8')
app=root/'app'
target=root/'dist'
target.mkdir(exist_ok=True)
assert m.AMD64
code='{CA61E3B2-3407-4187-9F48-78F7013FE9B4}'
upgrade='{EE77B729-6BD1-46A3-AB04-D12077BE3C47}'
def guid(key):return '{'+str(uuid.uuid5(uuid.UUID(upgrade),key)).upper()+'}'
msi=target/'Xingjian-1.2.1-x64.msi'
portable=target/'Xingjian-1.2.1-portable.zip'
dirs={'.':'INSTALLDIR','runtime':'Runtime','ui':'Interface','core':'Engine'}
files=[]
for path in sorted(app.rglob('*')):
    if not path.is_file():continue
    rel=path.relative_to(app)
    if str(rel)=='资料库位置.txt' or rel.parts[0]=='Data':continue
    assert str(rel.parent) in dirs and not path.is_symlink(),rel
    assert path.suffix.lower() in ('.ico','.exe','.txt','.dll','.pyd','.zip','._pth','.cat','.py','.css','.js','.html')
    if path.suffix in ('.txt','.html','.py','.js','.css'):
        data=path.read_bytes()
        assert all(v.encode() not in data for v in (str(Path.home()), str(root.parent)) if len(v)>5)
    files.append((path,rel))
with zipfile.ZipFile(portable,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for path,rel in files:z.write(path,Path('Xingjian')/rel)
with zipfile.ZipFile(portable) as z:assert z.testzip() is None
db=m.init_database(str(msi),schema,'Xingjian',code,'1.2.1','Xingjian')
db.Close()
lib=ctypes.WinDLL('msi')
handle=ctypes.c_uint()
page=root/'build'/'codepage.idt'
page.write_bytes(b'\r\n\r\n936\t_ForceCodepage\r\n')
assert lib.MsiOpenDatabaseW(str(msi),ctypes.c_void_p(1),ctypes.byref(handle))==0
try:
    assert lib.MsiDatabaseImportW(handle,str(page.parent),page.name)==0
    assert lib.MsiDatabaseCommit(handle)==0
finally:lib.MsiCloseHandle(handle)
db=m.OpenDatabase(str(msi),m.MSIDBOPEN_TRANSACT)
si=db.GetSummaryInformation(10)
si.SetProperty(m.PID_TEMPLATE,'x64;2052')
si.SetProperty(m.PID_WORDCOUNT,10)
si.SetProperty(m.PID_PAGECOUNT,500)
si.SetProperty(m.PID_APPNAME,'Xingjian')
si.SetProperty(m.PID_SUBJECT,'Xingjian Desktop')
si.Persist()
del si
def query(sql):
    v=db.OpenView(sql.replace('~',chr(96)))
    v.Execute(None)
    return v
def add(table,*rows):m.add_data(db,table,list(rows))
query("UPDATE ~Property~ SET ~Value~ = '2052' WHERE ~Property~ = 'ProductLanguage'").Close()
query("UPDATE ~Property~ SET ~Value~ = '星笺' WHERE ~Property~ = 'ProductName'").Close()
add('Property',('UpgradeCode',upgrade),('ARPPRODUCTICON','planet.exe'),('ARPNOMODIFY','1'),('INSTALLLEVEL','1'),('ARPCOMMENTS','本地项目记忆与星图挂件'))
add('Directory',('TARGETDIR',None,'SourceDir'),('LocalAppDataFolder','TARGETDIR','.'),('DesktopFolder','TARGETDIR','.'),
    ('ProgramMenuFolder','TARGETDIR','.'),('Apps','LocalAppDataFolder','Programs'),('INSTALLDIR','Apps','Xingjian'),
    ('Runtime','INSTALLDIR','runtime'),('Interface','INSTALLDIR','ui'),('Engine','INSTALLDIR','core'))
add('Feature',('Xingjian',None,'星笺','本地记忆星图与桌面挂件',1,1,'INSTALLDIR',0))
add('Icon',('planet.exe',m.Binary(str(root/'build'/'planet.ico'))))
add('LaunchCondition',('NOT ALLUSERS','请为当前用户安装星笺。'))
add('InstallExecuteSequence',*[r for r in sequence.InstallExecuteSequence if r[0] in
    'LaunchConditions CostInitialize FileCost CostFinalize InstallValidate InstallInitialize ProcessComponents UnpublishFeatures RemoveShortcuts RemoveRegistryValues RemoveFiles RemoveFolders InstallFiles CreateShortcuts WriteRegistryValues RegisterUser RegisterProduct PublishFeatures PublishProduct InstallFinalize'.split()])
add('InstallUISequence',('LaunchConditions',None,100),('CostInitialize',None,800),('FileCost',None,900),('CostFinalize',None,1000),('ExecuteAction',None,1300))
add('AdminExecuteSequence',*sequence.AdminExecuteSequence)
cab=m.CAB('Xingjian.cab')
stage=root/'build'/'cab'
stage.mkdir(exist_ok=True)
tempfile.tempdir=os.environ['TEMP']=os.environ['TMP']=str(stage)
# Preserve every 1.1.1 file key and component when adding new files.
files.sort(key=lambda pair: {'core/harvest.py':1,'Xingjian-LICENSE.txt':2}.get(pair[1].as_posix(),0))
for i,(path,rel) in enumerate(files,1):
    filekey='DesktopExe' if path.name=='星笺.exe' else 'File%d'%i
    comp='C'+filekey
    directory=dirs[str(rel.parent)]
    reg='Reg'+filekey
    add('Registry',(reg,1,r'Software\Xingjian\Components',filekey,'[INSTALLDIR]',comp))
    add('Component',(comp,guid(rel.as_posix()),directory,260,None,reg))
    add('FeatureComponents',('Xingjian',comp))
    staged=stage/filekey
    shutil.copyfile(path,staged)
    seq,_=cab.append(str(staged),path.name,filekey)
    ext=path.suffix[1:4].upper()
    short='XJ%06d'%i+('.'+ext if ext else '')
    filename=path.name if re.fullmatch(r'[A-Za-z0-9_]{1,8}(\.[A-Za-z0-9_]{1,3})?',path.name) else short+'|'+path.name
    add('File',(filekey,comp,filename,path.stat().st_size,'1.2.1.0' if filekey=='DesktopExe' else None,None,512,seq))
for kind in ('DesktopFolder','ProgramMenuFolder'):
    add('Shortcut',('Star'+kind,kind,'XINGJIAN|星笺','CDesktopExe','[#DesktopExe]',None,'星笺 · 本地项目记忆',None,'planet.exe',0,1,'INSTALLDIR'))
add('RemoveFile',*[(key+'Remove','CDesktopExe',None,key,2) for key in ['Runtime','Engine','Interface','INSTALLDIR']])
cab.commit(db)
db.Commit()
db.Close()
db=m.OpenDatabase(str(msi),m.MSIDBOPEN_READONLY)
for sql in ["SELECT ~Value~ FROM ~Property~ WHERE ~Property~='ProductName'","SELECT ~FileName~ FROM ~File~ WHERE ~File~='DesktopExe'","SELECT ~Name~ FROM ~Shortcut~ WHERE ~Shortcut~='StarDesktopFolder'"]:
    result=query(sql).Fetch().GetString(1)
    assert '星笺' in result,repr(result)
db.Close()
for dest in [msi,portable]:print(dest.name,dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())
print(len(files),'files verified')
