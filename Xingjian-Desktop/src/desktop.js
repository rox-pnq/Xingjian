const live=true;
document.body.classList.add('editing','desktop');
const host=window.chrome.webview;
const queue=new Map();
let seq=0;
function api(action,params={}){
  return new Promise((resolve,reject)=>{
    const id=++seq;
    const timeout=setTimeout(()=>{queue.delete(id);reject(Error('资料库响应超时，请刷新确认结果。'))},action.startsWith('pick_')?180000:30000);
    queue.set(id,{resolve,reject,timeout});
    host.postMessage(JSON.stringify({id,action,params}));
  });
}
function command(action,extra={}){
  host.postMessage('!'+JSON.stringify({action,...extra}));
}
function download(name,content){command('export',{name,content})}
function copy(text){command('copy',{text})}
async function previewImport(msg){
  try{
    const stats=await api('preview',{text:msg.text});
    const backup=stats.revisions!==undefined;
    const summary=backup?'空库恢复，共 '+stats.revisions+' 个版本。':'新增 '+stats.new+' 张卡片，跳过 '+stats.skipped+' 张已有卡片。';
    const confirm=btn(backup?'恢复备份':'确认导入',async()=>{
      confirm.disabled=true;
      try{
        const result=await api('commit');
        clearFields();$('archived').checked=false;await reload();
        $('modal').close();toast(result.warning||'已完成 · 当前共 '+state.cards.length+' 张卡片');
      }catch(e){error(e)}
    },'stack','primary');
    confirm.disabled=!(stats.new||stats.revisions);
    const actions=el('div','row');actions.append(confirm,btn('取消',()=>$('modal').close()));
    popup('导入预览',el('p','',msg.name),el('p','',summary),el('p','meta',(stats.titles||[]).slice(0,8).join(' · ')),actions);
    $('modal').addEventListener('close',()=>api('discard').catch(()=>{}),{once:true});
  }catch(e){popup('无法导入',el('p','error',e.message))}
}
let changed=false,syncing=false,ready=false;
async function refreshIfNeeded(){
  if(!ready||!changed||syncing||$('modal').open||document.hidden||queue.size||pointers.size)return;
  syncing=true;changed=false;
  const listScroll=$('collection').scrollTop;
  const infoScroll=$('detail').querySelector('.scroll')?.scrollTop;
  try{
    const data=await api('list');
    const fingerprint=cards=>cards.map(c=>c.id+'#'+c.version).join('|');
    if(fingerprint(state.cards)!==fingerprint(data.cards)){
      Object.assign(state,data);initData(current?.id);
      $('collection').scrollTop=listScroll;
      const sc=$('detail').querySelector('.scroll');
      if(sc&&infoScroll)sc.scrollTop=infoScroll;
      toast('已同步本地记忆');
    }
  }catch(e){toast(e.message)}
  finally{syncing=false}
}
host.addEventListener('message',event=>{
  let msg=event.data;
  if(msg.type==='import'){previewImport(msg);return}
  if(msg.type==='toast'){toast(msg.text);return}
  if(msg.type==='changed'){changed=true;refreshIfNeeded();return}
  if(msg.type==='codexStart'){
    followCodex=msg.enabled;
    const sw=$('codexStart');if(sw)sw.setAttribute('aria-checked',String(followCodex));
    return;
  }
  if(msg.type==='widget'){
    $('widget').classList.toggle('lit',msg.enabled);
    $('widget').title=msg.enabled?'隐藏桌面挂件':'显示桌面挂件';
    $('widget').setAttribute('aria-pressed',String(msg.enabled));return;
  }
  if(msg.type==='new'){if(!$('modal').open)formCard(null);return}
  if(msg.type==='harvest'){if(!$('modal').open)pickRun(msg.more?'pick_more':'pick_all');return}
  const task=queue.get(msg.id);if(!task)return;
  clearTimeout(task.timeout);queue.delete(msg.id);
  if(msg.error)task.reject(Error(msg.error));else task.resolve(msg.result);
});
$('mode').querySelector('span').textContent='本地资料库';
$('widget').onclick=()=>command('widget');
$('modal').addEventListener('close',()=>setTimeout(refreshIfNeeded,250));
document.addEventListener('visibilitychange',()=>refreshIfNeeded());
document.addEventListener('keydown',e=>{
  if(e.key==='F5'||(e.ctrlKey&&e.key.toLowerCase()==='r')){
    e.preventDefault();changed=true;refreshIfNeeded();return
  }
  if($('modal').open||!e.ctrlKey)return;
  if(e.key.toLowerCase()==='f'){e.preventDefault();$('search').focus();$('search').select()}
  if(e.key.toLowerCase()==='n'){e.preventDefault();formCard(null)}
});
let followCodex=false;
function desktopHelp(){
  const start=el('div','followRow');
  const sw=btn('跟随 Codex 启动',()=>command('codexStart'));
  sw.id='codexStart';sw.setAttribute('role','switch');sw.setAttribute('aria-checked',String(followCodex));
  start.append(sw,el('p','meta','开启后，登录 Windows 时启动本地检测程序。打开 Codex 桌面版后，星笺静默进入托盘，沿用挂件设置。'));
  const actions=el('div','row');
  actions.append(btn('交接 JSON',()=>{
    const now=new Date();now.setMinutes(now.getMinutes()-now.getTimezoneOffset());
    const cards=visible.map(({updated,version,archived,...record})=>record);
    const data={format:'LLM_CONTEXT_ARCHIVE',version:'1.0',archive_date:now.toISOString().slice(0,10),language:'zh-CN',memory_cards:cards};
    download('星笺交接-'+data.archive_date+'.json',JSON.stringify(data,null,2))
  },'stack'));
  actions.firstChild.disabled=!visible.length||$('archived').checked;
  const md=btn('导出 Markdown',()=>download('星笺选集.md',visible.map(c=>'## '+c.title+'\n\n'+c.date+' · '+c.project+'\n\n'+c.body).join('\n\n')),'download');
  md.disabled=!visible.length;actions.append(md);
  const repo=el('div','row');
  repo.append(btn('导入存档',()=>command('import'),'stack'),btn('完整备份',async()=>{try{download('星笺备份.json',JSON.stringify(await api('backup'),null,2))}catch(e){error(e)}},'box'),
  btn('资料库文件夹',()=>command('folder'),'stack'),btn('刷新',async()=>{try{await reload(current?.id);$('modal').close();toast('已刷新')}catch(e){error(e)}}));
  const credit=el('p','meta','设计参考 ');
  const source=el('a','','星汐 · Yuuyuko-uu');
  source.href='https://github.com/Yuuyuko-uu/dsh-xingxi';source.target='_blank';source.rel='noopener noreferrer';
  credit.append(source,'，感谢原作者。');
  popup('星笺 · 桌面版',credit,start,el('p','','单击桌面小星球打开星图，拖动可改变位置。右键菜单可调整大小、隐藏挂件或完全退出。关闭主窗口时，星笺会留在系统托盘。'),
    el('p','','拾星会按本地规则摘录所选会话的已完成对话，补星只读上次进度之后的内容。预览不写入。不会调用模型，摘录可能有遗漏，请核实后再使用。'),
    el('p','','拖动星空旋转，滚轮缩放，点击星点查看详情。Ctrl + F 搜索，Ctrl + N 新建，F5 检查更新。'),
    el('h3','','导出当前筛选的 '+visible.length+' 条记忆'),actions,
    el('h3','','本地资料库'),repo,
    el('p','meta','所有记忆保存在本机。完整备份包含历史版本和已归档记录。导出文件可能含有个人信息，请妥善保管。'));
}
async function boot(){
  try{
    await reload();ready=true;
    await pickInit();
    command('ready',{count:state.cards.length});
    refreshIfNeeded()
  }catch(e){popup('无法打开资料库',el('p','',e.message),btn('重试',()=>{$('modal').close();boot()}))}
}
