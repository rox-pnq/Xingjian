let picking={},pickBusy=false;
function showSource(text=''){
  const name=picking.name||'选择会话';
  $('pickName').textContent=name;
  $('pickSource').title=(picking.id?name+' → '+picking.project+' · ':'')+'切换会话和保存项目';
  $('pickStatus').textContent=text||(picking.previous?'上次整理 '+picking.previous:picking.id?'首次请点「拾星」':'先选择一个会话');
  $('pickStatus').title=$('pickStatus').textContent;
  $('harvest').classList.toggle('busy',pickBusy);
  $('pickSource').disabled=pickBusy;
  $('pickPreview').disabled=pickBusy||!picking.id;
  $('pickAll').disabled=pickBusy||!picking.id;
  $('pickMore').disabled=pickBusy||!picking.previous;
  $('pickMore').title=picking.previous?'只整理上次进度之后的新对话':'请先拾星，保存后即可补星';
}
async function pickInit(){
  try{picking=await api('pick_status');showSource()}
  catch(e){picking={};showSource(e.message)}
}
async function chooseSource(){
  if(pickBusy)return;
  pickBusy=true;showSource('正在读取会话名称…');
  try{
    const data=await api('pick_sources'),rows=data.threads;
    if(!rows.length)throw Error('还没有可用的本机 Codex 会话。');
    const source=el('select'),project=el('input'),projects=el('datalist');
    source.id='pickSelect';project.id='pickProject';project.maxLength=60;
    projects.id='pickProjects';project.setAttribute('list',projects.id);
    for(const g of new Set(['通用',...groups]))projects.append(new Option(g,g));
    for(const t of rows)source.append(new Option(t.name+'  ·  '+t.updated+'  ·  '+t.id.slice(-4),t.id));
    if(rows.some(t=>t.id===data.active))source.value=data.active;
    source.onchange=()=>{
      const item=rows.find(t=>t.id===source.value);
      project.value=item.project||item.name;
    };
    source.onchange();
    const a=el('label','pickField','Codex 会话'),b=el('label','pickField','保存到项目');
    a.append(source);b.append(project,projects);
    const feedback=el('div','error');
    const ok=btn('使用此会话',async()=>{
      ok.disabled=true;
      try{
        picking=await api('pick_bind',{id:source.value,project:project.value.trim()});
        showSource();$('modal').close();toast('已选择 '+picking.name+' · 保存到 '+picking.project);
      }catch(e){feedback.textContent=e.message}finally{ok.disabled=false}
    },'','primary');
    ok.id='pickBind';
    const actions=el('div','row');
    actions.append(ok,btn('取消',()=>$('modal').close()));
    popup('选择拾星会话',a,b,el('p','pickNote','星笺会记住你的选择。切换 Codex 窗口不会改变这里的会话。选择时只读取名称和时间，点击预览、拾星或补星才读取这条会话。'),feedback,actions);
  }catch(e){popup('无法选择会话',el('p','error',e.message))}
  finally{pickBusy=false;showSource()}
}
function showPreview(result){
  const parts=[el('p','',result.name+' → '+result.project+' · 可新增 '+result.new+' 条，已有 '+result.skipped+' 条，过滤 '+result.filtered+' 条。'),
    el('p','pickNote','仅预览，尚未写入。'+(result.new>30?'展示最近 30 条。':'')+'本机按规则摘录，可能遗漏上下文。保存时会标为「待核实」。')];
  for(const c of result.sample){
    const box=el('div','pickSample');
    box.append(el('strong','',c.date+'  '+c.title),el('div','',c.body));
    parts.push(box);
  }
  parts.push(btn('关闭预览',()=>$('modal').close()));
  popup('拾星预览',...parts);
}
async function pickRun(action){
  if(pickBusy||$('modal').open)return;
  if(!picking.id){await chooseSource();return}
  if(action==='pick_more'&&!picking.previous){toast('请先点一次「拾星」');return}
  pickBusy=true;showSource('正在本机整理…');
  let label='';
  try{
    const result=await api(action,{id:picking.id,project:picking.project});
    if(action==='pick_preview'){showPreview(result);return}
    picking=result;
    label=(result.new?'新增 '+result.new+' 条':'没有新增')+
      (result.skipped?' · 已有 '+result.skipped+' 条':'')+(result.filtered?' · 已过滤 '+result.filtered+' 条':'');
    if(result.new){
      clearFields();$('archived').checked=false;
      await reload(result.last);
    }
    toast(result.warning||label+(result.new?' · 已保存为待核实日志':''));
  }catch(e){popup('拾星提示',el('p','error',e.message));await pickInit()}
  finally{pickBusy=false;showSource(label)}
}
$('pickSource').onclick=chooseSource;
$('pickAll').onclick=()=>pickRun('pick_all');
$('pickMore').onclick=()=>pickRun('pick_more');
$('pickPreview').onclick=()=>pickRun('pick_preview');
