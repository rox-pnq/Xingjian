'use strict';
const $=id=>document.getElementById(id), state=JSON.parse($('data').textContent);
const ns='http://www.w3.org/2000/svg';
const paths={
  orbit:'M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20 M5 10Q-3 20 6 18Q18 15 22 7Q23 4 17 5 M12 10v4m-2-2h4',
  stack:'m12 3 10 5-10 5L2 8z M2 12l10 5 10-5M2 16l10 5 10-5',
  clock:'M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20 M12 6v6l4 2',
  search:'M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14 M15 15l6 6',
  filter:'M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7zM13 15h4v4h-4z',
  plus:'M12 5v14M5 12h14',minus:'M5 12h14',close:'M6 6l12 12M6 18 18 6',
  link:'M7 5a2 2 0 1 0 0 .1 M21 7a2 2 0 1 0 0 .1 M13 19a2 2 0 1 0 0 .1 M7 5l10 2 M6 7l4 10m2 0 6-8',
  fit:'M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5M12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6',
  tag:'M3 4h8l10 10-7 7L3 10z M8 7a1 1 0 1 0 .01 0',
  help:'M12 2a10 10 0 1 0 0 20a10 10 0 1 0 0-20 M9 9a3 3 0 1 1 4 3q-1 .5-1 2M12 17v.1',
  copy:'M9 8h11v13H9z M5 16H3V3h11v2',
  edit:'m4 16 12-12 4 4-12 12-5 1zM13 7l4 4',
  right:'m9 6 6 6-6 6',star:'M12 2q1 9 10 10-9 1-10 10-1-9-10-10 9-1 10-10z',
  pin:'M6 3h12l-2 9 3 4H5l3-4zM12 16v6',
  box:'M3 4h18v4H3z M5 8v12h14V8 M10 12h4',
  download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5'
};
function icon(name){
  const svg=document.createElementNS(ns,'svg'),p=document.createElementNS(ns,'path');
  for(const [k,v] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.7,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':true}))svg.setAttribute(k,v);
  p.setAttribute('d',paths[name]);svg.append(p);return svg;
}
document.querySelectorAll('[data-icon]').forEach(b=>b.prepend(icon(b.dataset.icon)));
const el=(tag,cls='',txt='')=>{const e=document.createElement(tag);e.className=cls;e.textContent=txt;return e};
function btn(label,fn,sym='',cls=''){
  const b=el('button',cls,label);b.type='button';if(sym)b.prepend(icon(sym));b.onclick=fn;return b;
}
const dot=color=>{const d=el('span','dot');d.style.setProperty('--c',color);return d};
let timer;
function toast(msg){$('toast').textContent=msg;$('toast').hidden=false;clearTimeout(timer);timer=setTimeout(()=>$('toast').hidden=true,3400)}
function popup(title,...parts){
  $('modalTitle').textContent=title;$('modalBody').replaceChildren(...parts);
  if(!$('modal').open)$('modal').showModal();
  $('modal').scrollTop=0;
}
$('dismiss').onclick=()=>$('modal').close();
const live=state.live, key=live?(location.hash.slice(1)||sessionStorage.getItem('xj')):'';
if(live){
  document.body.classList.add('editing');
  if(key){sessionStorage.setItem('xj',key);history.replaceState(null,'',location.pathname)}
  $('mode').querySelector('span').textContent='本地编辑';
}
async function api(action,params={}){
  if(!live)throw Error('请从资料库打开编辑星笺.cmd');
  let res;
  try{res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Xingjian':key},body:JSON.stringify({action,params})})}
  catch{throw Error('编辑器已断开，请重新打开编辑星笺.cmd')}
  if(res.status===403)throw Error('编辑会话已失效，请重新打开编辑星笺.cmd');
  let obj=await res.json();if(!res.ok)throw Error(obj.error||'读取失败');return obj;
}
const colors=['#87d9ff','#c0a3ff','#ffca8b','#77e4bd','#ff9bb8','#bfe18d','#92a2ff'];
const kinds=['项目','决定','偏好','资料','日志'],statuses=['进行中','暂停','已完成','候选','待核实','记录'];
let mode='map',all=[],visible=[],groups=[],current=null,byId=new Map(),relations=new Map(),palette=new Map();
let focusId=null;
const norm=s=>s.normalize('NFKC').toLowerCase();
const isMobile=()=>matchMedia('(max-width:870px)').matches;
function options(node,values,first){
  let old=node.value;node.replaceChildren();
  if(first)node.add(new Option(first,''));
  for(const value of values)node.add(new Option(value,value));
  if(values.includes(old))node.value=old;
}
const color=c=>palette.get(c.project)||colors[0];
function calcRelations(){
  relations.clear();
  const members=new Map(),tags=new Map();
  function append(map,k,v){if(!map.has(k))map.set(k,[]);map.get(k).push(v)}
  for(const c of all){append(members,c.project,c);for(const t of c.tags)append(tags,t,c)}
  for(const c of all){
    let candidates=new Set([...(members.get(c.project)||[]).slice(0,100)]);
    for(const t of c.tags)for(const x of tags.get(t).slice(0,60))candidates.add(x);
    candidates.delete(c);
    relations.set(c.id,[...candidates].map(x=>[x,
      (x.project===c.project?7:0)+x.tags.filter(t=>c.tags.includes(t)).length*3+
      (x.kind==='项目'?1:0)+(x.kind===c.kind?1:0)]).sort((a,b)=>b[1]-a[1]).map(t=>t[0]));
  }
}
function initData(prefer){
  all=state.cards.filter(c=>!!c.archived===$('archived').checked);
  byId=new Map(all.map(c=>[c.id,c]));
  const sizes=new Map();
  for(const c of all)sizes.set(c.project,(sizes.get(c.project)||0)+1);
  groups=[...sizes.keys()].sort((a,b)=>Number(a==='通用')-Number(b==='通用')||sizes.get(b)-sizes.get(a));
  palette=new Map(groups.map((g,i)=>[g,colors[i%colors.length]]));
  options($('project'),groups,'全部项目');options($('kind'),kinds,'全部类型');options($('status'),statuses,'全部状态');
  calcRelations();current=byId.get(prefer)||null;applyFilter();
}
function applyFilter(){
  const words=norm($('search').value).trim().split(/\s+/).filter(Boolean);
  const filters=['project','kind','status'];
  visible=all.filter(c=>{
    if(!filters.every(k=>!$(k).value||c[k]===$(k).value))return false;
    let s=norm([c.title,c.project,...c.tags,c.body,c.date,c.status,c.kind].join(' '));
    return words.every(w=>s.includes(w));
  });
  const priority=c=>(c.pinned?4:0)+(c.kind==='项目'?2:0)+(c.kind==='日志'?0:1);
  if(mode!=='time')visible.sort((a,b)=>priority(b)-priority(a));
  if(!visible.includes(current))current=visible[0]||null;
  $('filters').classList.toggle('on',filters.some(k=>$(k).value)||$('archived').checked);
  $('stats').textContent=(visible.length===all.length?visible.length:visible.length+' / '+all.length)+' 条记忆   ·   '+
    new Set(visible.map(c=>c.project).filter(x=>x!=='通用')).size+' 个项目   ·   '+visible.filter(c=>c.kind==='日志').length+' 篇日志';
  $('empty').hidden=!!visible.length;
  $('empty').querySelector('h2').textContent=all.length?'没有匹配的记忆':$('archived').checked?'暂无归档':'还没有记忆';
  $('empty').querySelector('p').textContent=all.length||$('archived').checked?'换个关键词，或清除当前筛选。':'向 Codex 说「用星笺记住这次进度」。';
  $('legend').replaceChildren();
  for(const g of groups){
    const short=g==='通用'?'通用记忆':g.length>13?g.slice(0,12)+'…':g;
    const b=btn(short,()=>{$('project').value=$('project').value===g?'':g;applyFilter()});
    b.prepend(dot(palette.get(g)));b.title='筛选 · '+g;b.classList.toggle('off',!!$('project').value&&$('project').value!==g);$('legend').append(b);
  }
  renderDetail();renderList();buildGraph();
}
function clearFields(){for(const id of ['search','project','kind','status'])$(id).value=''}
function resetFilters(){
  clearFields();$('archived').checked=false;$('filterPanel').hidden=true;initData(current?.id)
}
$('search').oninput=applyFilter;
for(const id of ['kind','project','status'])$(id).onchange=applyFilter;
$('archived').onchange=()=>{clearFields();initData()};
$('clear').onclick=$('resetFilter').onclick=resetFilters;
$('filters').onclick=()=>$('filterPanel').hidden=!$('filterPanel').hidden;
document.addEventListener('pointerdown',e=>{
  if(!e.target.closest('#filterPanel,#filters'))$('filterPanel').hidden=true;
  if(isMobile()&&!e.target.closest('aside,dialog')&&!$('modal').open)$('detail').classList.remove('show')
});
document.onkeydown=e=>{
  if($('modal').open)return;
  if(e.key==='Escape'){$('filterPanel').hidden=true;$('detail').classList.remove('show')}
  if(e.key==='/'&&!['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName)){e.preventDefault();$('search').focus()}
};
function select(c){
  if(!c)return;
  current=c;
  if(!visible.includes(c)){clearFields();applyFilter()}
  else{renderDetail();document.querySelectorAll('.card').forEach(x=>x.classList.toggle('active',x.dataset.id===c.id));schedule()}
  $('detail').classList.add('show');
}
function statusPill(c){return el('span','pill '+(c.status==='已完成'?'ok':c.status==='暂停'?'pause':''),c.status)}
function renderDetail(){
  const a=$('detail'),c=current;
  a.replaceChildren();
  if(!c){a.classList.remove('show');const s=el('div','scroll');s.append(el('h2','','记忆详情'),el('p','meta','选择星点或卡片，查看原文与关联记忆。'));a.append(s);return}
  a.style.setProperty('--active',color(c));
  const top=el('div','between sidehead'),name=el('span','row','记忆详情');
  name.prepend(icon('star'));
  const close=btn('',()=>a.classList.remove('show'),'close','square mobile');close.ariaLabel='关闭详情';
  top.append(name,el('span','counter','v'+c.version),close);
  const s=el('div','scroll'),label=el('div','cluster',c.kind==='项目'?'项目概览':c.project);
  label.prepend(dot(color(c)));if(c.pinned)label.append(icon('pin'));
  const tags=el('div','tags');
  if(c.kind!=='项目')tags.append(el('span','pill',c.kind));
  if(c.status!=='记录')tags.append(statusPill(c));
  if(c.archived)tags.append(el('span','pill','已归档'));
  for(const tag of c.tags){
    tags.append(btn('# '+tag,()=>{clearFields();$('search').value=tag;applyFilter();a.classList.remove('show')},'','pill'))
  }
  const source=c.source.startsWith('上下文存档 · ')?'上下文存档':c.source;
  const body=el('div','body',c.body);
  if(c.kind==='项目'&&source==='上下文存档'&&c.body.split('\n').every(line=>line.includes(' · '))){
    body.replaceChildren();
    for(const line of c.body.split('\n')){
      const i=line.indexOf(' · '),key=line.slice(0,i),value=line.slice(i+3);
      const item=el('div','fieldline');item.append(el('small','',key));
      if(key==='公开链接'&&/^https:\/\/[^\s]+$/.test(value)){
        const link=el('a','',value);link.href=value;link.rel='noreferrer noopener';link.target='_blank';item.append(link)
      }else item.append(value);
      body.append(item)
    }
  }
  s.append(label,el('h2','',c.title),tags,el('div','meta',c.date+'  ·  '+source),body);
  const peers=relations.get(c.id)||[];
  if(peers.length){
    s.append(el('hr'),el('h3','','关联记忆'));
    for(const x of peers.slice(0,4)){
      let b=btn('',()=>select(x),'','related');b.append(dot(color(x)),el('span','',x.title),icon('right'));s.append(b);
    }
  }
  const act=el('div','actionbar');
  act.append(btn('复制',()=>copy(c.title+'\n'+c.body),'copy'));
  if(live){
    if(!c.archived)act.append(btn('编辑',()=>formCard(c),'edit'));
    act.append(btn('版本',()=>historyDialog(c),'clock'));
    const archiveButton=btn('',()=>archiveDialog(c),'box');
    archiveButton.title=archiveButton.ariaLabel=c.archived?'取消归档':'归档';act.append(archiveButton)
  }else act.append(btn('导出卡片',()=>download(c.title+'.md','# '+c.title+'\n\n'+c.date+' · '+c.project+'\n\n'+c.body),'download'));
  a.append(top,s,act);
}
function renderList(){
  const wrap=$('collection');wrap.hidden=mode==='map';wrap.replaceChildren();
  if(wrap.hidden)return;
  const grid=el('div','grid');if(mode==='list')wrap.append(grid);
  let group=grid,day=null;
  for(const c of visible){
    if(mode==='time'&&day!==c.date){
      day=c.date;group=el('div','timeline');
      wrap.append(el('div','day',day+'   ·   '+visible.filter(a=>a.date===day).length+' 条'),group)
    }
    const b=btn('',()=>select(c),'','card'+(c===current?' active':''));
    b.dataset.id=c.id;b.style.setProperty('--c',color(c));
    const top=el('div','cluster',c.project);top.prepend(dot(color(c)));
    if(c.pinned)top.append(icon('pin'));
    b.append(top,el('strong','',c.title),el('p','',c.body.slice(0,235)),el('small','',c.kind+'  ·  '+(c.status==='记录'?'':c.status+'  ·  ')+c.date));
    group.append(b);
  }
}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{
  mode=b.dataset.tab;
  for(const t of document.querySelectorAll('[data-tab]')){t.classList.toggle('on',b===t);t.setAttribute('aria-pressed',String(b===t))}
  document.querySelector('h1').textContent=({map:'记忆星图',list:'记忆卡',time:'时间线'})[mode];
  $('stage').classList.toggle('other',mode!=='map');$('tip').hidden=true;
  $('detail').classList.remove('show');applyFilter();$('collection').scrollTop=0;
});
function download(name,content){
  const link=el('a');link.href=URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}));
  link.download=name.replace(/[<>:"/\\|?*\x00-\x1F]/g,'_');link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
async function copy(text){
  try{await navigator.clipboard.writeText(text);toast('已复制记忆')}
  catch{const t=el('textarea');t.value=text;t.readOnly=true;popup('复制记忆',t);t.select()}
}
function help(){
  const parts=[
    el('p','',live?'编辑模式仅连接本机，修改后会刷新磁盘上的离线星图。闲置 30 分钟后编辑服务会退出。':'这是本地只读快照。保存新记忆后重新加载页面即可查看。若要编辑或还原旧版本，请打开同目录的「编辑星笺.cmd」。'),
    el('p','','拖动星空旋转，滚轮或双指缩放，点星点看详情。点击图例按项目筛选。连线表示同项目或共享标签，距离只用于布局。'),
    el('p','','按 / 搜索，空格分隔多个关键词。时间线按照卡片日期排列，导入的历史片段统一使用存档日期。'),
    el('p','meta','本地更新时间 '+(state.generated||'').replace('T',' ')+'。导出文件可能包含个人路径和历史内容，请妥善保管。')
  ];
  const actions=el('div','row');
  const packet=btn('交接 JSON',()=>{
    const now=new Date();now.setMinutes(now.getMinutes()-now.getTimezoneOffset());
    const cards=visible.map(({updated,version,archived,...record})=>record);
    const data={format:'LLM_CONTEXT_ARCHIVE',version:'1.0',archive_date:now.toISOString().slice(0,10),language:'zh-CN',memory_cards:cards};
    download('星笺交接-'+data.archive_date+'.json',JSON.stringify(data,null,2))
  },'stack');
  packet.disabled=!visible.length||$('archived').checked;actions.append(packet);
  parts.push(el('p','','交接 JSON 仅包含当前筛选的 '+visible.length+' 张卡片，不带旧版本。导回星笺时，已有编号会被跳过。'));
  actions.append(btn('导出当前结果',()=>download('星笺选集.md',visible.map(c=>'## '+c.title+'\n\n'+c.date+' · '+c.project+'\n\n'+c.body).join('\n\n')),'download'));
  if(live){
    actions.append(btn('完整备份',async()=>{try{download('星笺备份.json',JSON.stringify(await api('backup'),null,2))}catch(e){error(e)}},'box'),
      btn('刷新',async()=>{try{await reload(current?.id);$('modal').close();toast('已刷新')}catch(e){error(e)}}),
      btn('结束编辑',async()=>{try{await api('close');sessionStorage.removeItem('xj');popup('编辑器已关闭',el('p','','可以关闭此页面。下次编辑请重新打开启动器。'))}catch(e){error(e)}}))
  }
  popup('星笺 · 使用说明',...parts,actions)
}
$('help').onclick=$('mode').onclick=help;
function error(e){
  const m=$('modalBody');m.querySelector('.error')?.remove();m.append(el('p','error',e.message));m.lastChild.scrollIntoView({block:'nearest'});
}
async function reload(prefer){Object.assign(state,await api('list'));initData(prefer)}
async function mutate(action,params){
  const buttons=[...$('modalBody').querySelectorAll('button')];
  buttons.forEach(b=>b.disabled=true);
  try{
    const r=await api(action,params);
    clearFields();$('archived').checked=false;await reload(r.id);
    $('modal').close();toast(r.warning||'已保存 · v'+r.version);if(!r.archived)select(byId.get(r.id));else $('detail').classList.remove('show');
  }catch(e){error(e)}finally{buttons.forEach(b=>b.disabled=false)}
}
function formCard(c){
  const form=el('form'),fields={};
  const now=new Date();now.setMinutes(now.getMinutes()-now.getTimezoneOffset());
  function field(k,title,value,choices,typ='text',max=90,container=form){
    const l=el('label','',title),node=el(choices?'select':k==='body'?'textarea':'input');
    if(choices)options(node,choices);
    else if(k!=='body')node.type=typ;
    node.name=k;node.maxLength=max;node.required=k!=='tags'&&typ!=='checkbox';
    if(typ==='checkbox')node.checked=value;else node.value=value;
    if(typ==='checkbox')l.prepend(node);else l.append(node);
    container.append(l);fields[k]=node;return node;
  }
  field('title','标题',c?.title||'');
  const pair=el('div','pair');form.append(pair);
  const pr=field('project','项目',c?.project||$('project').value||'通用',null,'text',60,pair);
  const dl=el('datalist');dl.id='projects';
  for(const p of groups)dl.append(new Option(p,p));pr.setAttribute('list','projects');form.append(dl);
  field('date','日期',c?.date||now.toISOString().slice(0,10),null,'date',10,pair);
  const pair2=el('div','pair');form.append(pair2);
  field('kind','类型',c?.kind||'资料',kinds,'',90,pair2);field('status','状态',c?.status||'记录',statuses,'',90,pair2);
  field('body','内容',c?.body||'',null,'text',12000).placeholder='写下进度、决定和下一步。请勿记录密码或令牌。';
  field('tags','标签（逗号分隔）',c?.tags.join('，')||'',null,'text',400);
  field('pinned',' 置顶到恢复摘要',c?.pinned||false,null,'checkbox');
  const row=el('div','row'),save=el('button','primary','保存记忆');save.type='submit';row.append(save);form.append(row);
  form.onsubmit=e=>{
    e.preventDefault();const card=Object.fromEntries(new FormData(form));
    card.tags=card.tags.split(/[,，]/).map(x=>x.trim()).filter(Boolean);card.pinned=fields.pinned.checked;
    card.source='本地编辑';mutate('save',c?{card,id:c.id,expected_version:c.version}:{card})
  };
  popup(c?'编辑记忆':'新建记忆',form);fields.title.focus();
}
$('add').onclick=()=>formCard(null);
function archiveDialog(c){
  const op=c.archived?'取消归档':'归档';
  popup(op+'记忆',el('p','',c.title+' · '+(c.archived?'将重新出现在星图和搜索结果中。':'将从默认列表隐藏，可通过筛选器查看已归档的卡片。')),
    btn(op,()=>mutate('archive',{id:c.id,expected_version:c.version,archived:!c.archived}),'box','primary'))
}
async function historyDialog(c){
  try{
    const r=await api('read',{id:c.id});
    const buttons=r.history.map(h=>btn('v'+h.version+'   ·   '+new Date(h.stamp).toLocaleString('zh-CN')+(h.archived?' · 已归档':''),async()=>{
      try{
        const prev=(await api('read',{id:c.id,version:h.version})).card;
        const row=el('div','row');row.append(btn('返回版本列表',()=>historyDialog(c)));
        if(h.version!==r.card.version)row.append(btn('恢复此版本',()=>mutate('restore',{id:c.id,expected_version:r.card.version,version:h.version}),'clock','primary'));
        popup('版本 v'+h.version,el('p','',prev.project+' · '+prev.title+' · '+prev.status+(prev.archived?' · 已归档':'')),el('div','body',prev.body),row)
      }catch(e){error(e)}
    },'clock','related'));
    popup('最近版本',el('p','','恢复会生成新版本，保留原有历史及所选版本的归档状态。'),...buttons)
  }catch(e){toast(e.message)}
}
