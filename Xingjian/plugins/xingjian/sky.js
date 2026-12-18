const canvas=$('sky'),ctx=canvas.getContext('2d',{alpha:false});
let width=0,height=0,ratio=1,skyBg=null,centers=[],points=[],edges=[],screen=[],labelBoxes=[];
let hovered=null,zoom=1,yaw=0,pitch=0,showLines=true,showNames=true,pending=false;
const tau=Math.PI*2;
function rng(seed){return ()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}}
function circle(g,x,y,r,fill){
  g.beginPath();g.arc(x,y,r,0,tau);g.fillStyle=fill;g.fill()
}
function halo(g,x,y,r,col,alpha=1){
  const grad=g.createRadialGradient(x,y,0,x,y,r);
  grad.addColorStop(0,col);grad.addColorStop(.28,col+'82');grad.addColorStop(1,col+'00');
  g.globalAlpha=alpha;g.fillStyle=grad;g.fillRect(x-r,y-r,2*r,2*r);g.globalAlpha=1
}
function background(){
  const bg=skyBg=document.createElement('canvas');bg.width=canvas.width;bg.height=canvas.height;
  const g=bg.getContext('2d');g.scale(ratio,ratio);
  const rand=rng(1701),w=width,h=height;
  g.fillStyle='#060a16';g.fillRect(0,0,w,h);
  halo(g,w*.28,h*.44,w*.74,'#15284a',.64);
  halo(g,w*.83,h*.38,w*.49,'#332758',.37);
  halo(g,w*.5,h*.97,w*.54,'#1a1a47',.4);
  const gauss=()=>rand()+rand()+rand()+rand()-2;
  const dust=document.createElement('canvas');dust.width=Math.ceil(w*.6);dust.height=Math.ceil(h*.6);
  const d=dust.getContext('2d'),cloud=d.createImageData(dust.width,dust.height);
  const grid=Array.from({length:65536},()=>rand());
  function noise(x,y){
    let a=Math.floor(x),b=Math.floor(y);const f=(i,j)=>grid[(i&255)+((j&255)<<8)];
    x-=a;y-=b;x=x*x*(3-2*x);y=y*y*(3-2*y);
    return (1-y)*((1-x)*f(a,b)+x*f(a+1,b))+y*((1-x)*f(a,b+1)+x*f(a+1,b+1))
  }
  for(let j=0,k=0;j<dust.height;j++)for(let i=0;i<dust.width;i++,k+=4){
    const x=i/dust.width,y=j/dust.height,a=x*6,b=y*6;
    const v=noise(a,b)*.43+noise(2*a,2*b)*.26+noise(5*a,5*b)*.16+noise(13*a,13*b)*.1+rand()*.05;
    const dist=(y-.79+.55*x-.10*Math.cos(x*6)+.16*(v-.5));
    const q=Math.exp(-dist*dist*29)*v*v;
    const hue=noise(a*.55,b*.55);
    cloud.data[k]=q*(42+72*hue);
    cloud.data[k+1]=q*(70-30*hue);
    cloud.data[k+2]=q*143;
    cloud.data[k+3]=255
  }
  d.putImageData(cloud,0,0);g.globalCompositeOperation='lighter';g.drawImage(dust,0,0,w,h);
  for(let i=0;i<Math.min(7200,w*h/230);i++){
    const t=rand(),x=t*w,y=rand()>.49?rand()*h:h*(.81-.57*t+.1*Math.cos(t*6))+gauss()*h*.145;
    const bright=rand()**5;
    g.globalAlpha=.1+bright*.57;circle(g,x,y,.22+rand()*.65,rand()>.3?'#aac5f3':'#ffe1bd');
    if(bright>.96)halo(g,x,y,3.6,'#95c4fc',.22);
  }
  g.globalAlpha=1;g.globalCompositeOperation='source-over';
  const fade=g.createLinearGradient(0,0,0,h);
  fade.addColorStop(0,'#060a16e0');fade.addColorStop(.22,'#060a1600');fade.addColorStop(.78,'#060a1600');fade.addColorStop(1,'#060a16e8');
  g.fillStyle=fade;g.fillRect(0,0,w,h);
  const edge=g.createLinearGradient(w-55,0,w,0);edge.addColorStop(0,'#060a1600');edge.addColorStop(1,'#0a0f1fbb');g.fillStyle=edge;g.fillRect(w-55,0,55,h);
}
function drawOrbit(x,y,r,rad){
  ctx.save();ctx.translate(x,y);ctx.rotate(rad);
  ctx.lineWidth=.75;ctx.strokeStyle='#a7caff17';
  ctx.beginPath();ctx.ellipse(0,0,r,r*.79,0,0,tau);ctx.stroke();
  ctx.strokeStyle='#a7caff21';ctx.setLineDash([1,7]);
  ctx.beginPath();ctx.ellipse(0,0,r*1.06,r*.84,0,0,tau);ctx.stroke();ctx.setLineDash([]);
  for(let i=0;i<72;i++){
    const a=i*tau/72,q=i%6===0?6:2;
    ctx.beginPath();ctx.moveTo(r*Math.cos(a),r*.79*Math.sin(a));ctx.lineTo((r+q)*Math.cos(a),(r*.79+q)*Math.sin(a));ctx.stroke();
  }
  ctx.restore()
}
function layout(n,mobile){
  if(n===1)return [[.5,.49,.41]];
  if(n===2)return mobile?[[.46,.26,.32],[.54,.74,.32]]:[[.29,.53,.26],[.72,.39,.23]];
  if(n===3)return mobile?[[.36,.24,.30],[.67,.61,.26],[.28,.81,.22]]:[[.29,.445,.263],[.735,.283,.207],[.64,.77,.198]];
  const cols=Math.max(2,Math.ceil(Math.sqrt(n*(mobile?.7:1.45)))),rows=Math.ceil(n/cols);
  return Array.from({length:n},(_,i)=>[((i%cols)+.5)/cols,(Math.floor(i/cols)+.5)/rows,.43/cols])
}
function buildGraph(){
  if(mode!=='map')return;
  const bounds=canvas.getBoundingClientRect();
  if(!bounds.width||!bounds.height)return;
  const dpr=Math.min(2,window.devicePixelRatio||1);
  if(bounds.width!==width||bounds.height!==height||ratio!==dpr){
    width=bounds.width;height=bounds.height;ratio=dpr;
    canvas.width=width*ratio;canvas.height=height*ratio;
    ctx.setTransform(ratio,0,0,ratio,0,0);background()
  }
  points=[];edges=[];centers=[];hovered=null;$('tip').hidden=true;
  const mobile=width<530&&height>510;
  const top=mobile?121:height<510?64:108,bottom=mobile?120:height<510?56:92;
  const w=width,h=Math.max(110,height-top-bottom),proj=groups.filter(g=>visible.some(c=>c.project===g));
  const xy=layout(proj.length,mobile);
  let maxPoints=650;
  for(let j=0;j<proj.length&&maxPoints>0;j++){
    const g=proj[j],cards=visible.filter(c=>c.project===g).slice(0,maxPoints);maxPoints-=cards.length;
    const [xx,yy,rr]=xy[j],cx=xx*w,cy=top+yy*h;
    const r=Math.min(w*rr,h*(proj.length===1?.53:proj.length>3?.44/Math.ceil(proj.length/Math.ceil(Math.sqrt(proj.length*(mobile?.7:1.45)))):mobile?.25:j===0?.39:.30));
    const rand=rng(240+j*30);
    let local=[];
    for(let i=0;i<cards.length;i++){
      const c=cards[i],ang=i*2.39996+.8*j,dist=i?r*(.2+.80*Math.sqrt(i/cards.length)):0;
      const p={c,x:cx+Math.cos(ang)*dist,y:cy+Math.sin(ang)*dist*.85,z:(rand()-.5)*r*.9,hub:i===0,r,idx:i};
      if(!i){p.z=0;centers.push(p)}
      else{
        const near=local.map(q=>[q,Math.hypot(q.x-p.x,q.y-p.y)*(q.c.tags.some(t=>c.tags.includes(t))?.74:1)]).sort((a,b)=>a[1]-b[1]);
        edges.push([near[0][0],p]);
        if(i>2&&i%3!==0&&near[1][1]<r*.76)edges.push([near[1][0],p]);
      }
      local.push(p);points.push(p)
    }
  }
  if(maxPoints===0&&visible.length>650)$('stats').textContent='星图显示前 650 / '+visible.length+' 条 · 可筛选';
  for(let i=0;i<centers.length;i++){
    for(let j=i+1;j<centers.length;j++){
      const a=points.filter(p=>p.c.project===centers[i].c.project);
      const b=points.filter(p=>p.c.project===centers[j].c.project);
      let best=Infinity,pair;
      for(const x of a)for(const y of b){
        if(!x.c.tags.some(t=>y.c.tags.includes(t)))continue;
        const d=Math.hypot(x.x-y.x,x.y-y.y);
        if(d<best){best=d;pair=[x,y,true]}
      }
      if(pair)edges.push(pair)
    }
  }
  schedule()
}
function schedule(){
  if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;if(mode==='map'&&skyBg)paint()})}
}
function project(p){
  const x=p.x-width/2,y=p.y-height/2;
  const x1=x*Math.cos(yaw)+p.z*Math.sin(yaw),z1=p.z*Math.cos(yaw)-x*Math.sin(yaw);
  const y1=y*Math.cos(pitch)-z1*Math.sin(pitch),z2=z1*Math.cos(pitch)+y*Math.sin(pitch);
  const scale=zoom*1.65/(1.65-z2/Math.max(width,height));
  p.sx=x1*scale+width/2;p.sy=y1*scale+height/2;p.scale=scale;
}
function star(p,lit,dim){
  const x=p.sx,y=p.sy,active=current===p.c,c=color(p.c);
  const base=p.hub?7:p.c.pinned?5:p.c.kind==='日志'?2.55:3.5;
  const r=(lit?base+1:base)*Math.max(.8,Math.min(1.45,Math.sqrt(p.scale)));
  p.radius=r;
  if(p.hub||lit){
    halo(ctx,x,y,r*8,c,.25);
    halo(ctx,x,y,r*3.9,c,.4);
    const size=r*2.65;
    ctx.save();ctx.translate(x,y);ctx.rotate(.08);ctx.fillStyle=c+'df';
    ctx.beginPath();ctx.moveTo(-size,0);ctx.quadraticCurveTo(-1,-1,0,-size*1.23);ctx.quadraticCurveTo(1,-1,size,0);
    ctx.quadraticCurveTo(1,1,0,size*1.23);ctx.quadraticCurveTo(-1,1,-size,0);ctx.fill();ctx.restore()
  }
  halo(ctx,x,y,r*3.5,c,dim?.12:.55);
  ctx.globalAlpha=dim?.42:1;
  circle(ctx,x,y,r,c);circle(ctx,x,y,r*.61,'#ffffff');
  if(active||hovered===p){
    ctx.strokeStyle=c+'a5';ctx.lineWidth=1.05;ctx.beginPath();ctx.arc(x,y,r+8,0,tau);ctx.stroke();
    ctx.setLineDash([2,5]);ctx.strokeStyle=c+'80';ctx.beginPath();ctx.arc(x,y,r+14,0,tau);ctx.stroke();ctx.setLineDash([]);
  }
  ctx.globalAlpha=1
}
function nameTag(p){
  const main=p.hub,active=current===p.c,small=width<600;
  let text=main&&p.c.pinned&&visible.length>1?(p.c.project==='通用'?'通用记忆':p.c.project):p.c.title.replace(/^\d+ · /,'');
  if(active&&!main)text=p.c.title;
  if(text.length>(small?11:15))text=text.slice(0,small?10:14)+'…';
  const size=main?(small?12:15):small?11:12;
  ctx.font=(main?600:400)+' '+size+'px "Segoe UI","Microsoft YaHei UI",sans-serif';
  const tw=ctx.measureText(text).width,w=tw+(main?24:12),h=main?29:21;
  const choices=main?[[0,34],[0,-34]]:[[0,22],[0,-22],[w/2+12,0],[-w/2-12,0]];
  for(const [ox,oy] of choices){
    const x=Math.min(width-w-7,Math.max(7,p.sx+ox-w/2)),y=p.sy+oy-h/2;
    if(p.sx<0||p.sx>width||y<(height<510?50:94)||y+h>height-(height<510?44:70))continue;
    if(labelBoxes.some(b=>x<b.x+b.w+2&&x+w>b.x-2&&y<b.y+b.h+2&&y+h>b.y-2))continue;
    if(!main&&!active&&screen.some(q=>q!==p&&Math.abs(q.sx-x-w/2)<w/2+4&&Math.abs(q.sy-y-h/2)<h/2+4))continue;
    const col=color(p.c);
    ctx.beginPath();ctx.roundRect(x,y,w,h,main?9:6);ctx.fillStyle=main?'#101935ef':'#080e20b0';ctx.fill();
    if(main||active){ctx.strokeStyle=col+'6e';ctx.lineWidth=.8;ctx.stroke()}
    ctx.fillStyle=main?col:active?'#ffffff':'#c2cee4';ctx.textBaseline='middle';ctx.textAlign='center';ctx.fillText(text,x+w/2,y+h/2);
    labelBoxes.push({x,y,w,h,p});return;
  }
}
function paint(){
  ctx.drawImage(skyBg,0,0,width,height);
  for(const p of points)project(p);
  for(const p of centers)if(p.r>46&&points.length>3)drawOrbit(p.sx,p.sy,p.r*p.scale*1.12,-.35);
  let hot=hovered?.c||current;
  const connected=new Set([hot]);
  for(const [a,b] of edges){if(a.c===hot)connected.add(b.c);if(b.c===hot)connected.add(a.c)}
  if(showLines)for(const [a,b,cross] of edges){
    const lit=a.c===hot||b.c===hot;
    const col=cross?'#ffe2b0':color(a.c);
    ctx.strokeStyle=col+(lit?'d8':hovered?'20':cross?'88':'58');
    ctx.lineWidth=lit?1.4:.9;
    if(cross)ctx.setLineDash([3,5]);
    ctx.beginPath();ctx.moveTo(a.sx,a.sy);
    if(cross)ctx.quadraticCurveTo((a.sx+b.sx)/2+10,(a.sy+b.sy)/2-28,b.sx,b.sy);else ctx.lineTo(b.sx,b.sy);
    ctx.stroke();if(cross)ctx.setLineDash([])
  }
  screen=points.filter(p=>p.sx>=-10&&p.sx<width+10&&p.sy>=-10&&p.sy<=height+10).sort((a,b)=>a.scale-b.scale);
  for(const p of screen)star(p,p.c===hot,hovered&&!connected.has(p.c));
  labelBoxes=[];
  const weight=p=>p.hub?8:p.c===current?7:p.c.pinned?6:p.c.kind==='日志'?0:1;
  for(const p of [...screen].sort((a,b)=>weight(b)-weight(a))){
    if(!showNames&&p.c!==current)continue;
    if(!p.hub&&p.c!==current&&zoom<1.35&&(p.idx% (width<620?5:3)!==1||points.length>90||hovered&&!connected.has(p.c)))continue;
    nameTag(p)
  }
}
function findPoint(x,y){
  const label=labelBoxes.find(b=>x>=b.x&&x<=b.x+b.w&&y>=b.y&&y<=b.y+b.h);
  if(label)return label.p;
  let min=width<590?21:15,hit=null;
  for(const p of screen){let d=Math.hypot(x-p.sx,y-p.sy);if(d<min){min=d;hit=p}}
  return hit
}
let pointers=new Map(),start=null,pinch=0;
const gap=()=>{const [p,q]=[...pointers.values()];return Math.hypot(p.x-q.x,p.y-q.y)};
function point(e){let box=canvas.getBoundingClientRect();return {x:e.clientX-box.left,y:e.clientY-box.top}}
canvas.onpointerdown=e=>{
  if(e.button!==0)return;
  const p=point(e);canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,p);
  if(pointers.size===1)start={...p,drag:false};
  if(pointers.size===2){pinch=gap();start.drag=true}
  $('tip').hidden=true;hovered=null;canvas.style.cursor='grabbing'
};
canvas.onpointermove=e=>{
  const p=point(e),old=pointers.get(e.pointerId);
  if(old){
    pointers.set(e.pointerId,p);
    if(pointers.size===2){const now=gap();if(pinch>1)setZoom(zoom*now/pinch);pinch=now;return}
    if(Math.hypot(p.x-start.x,p.y-start.y)>4)start.drag=true;
    if(start.drag){yaw+=(p.x-old.x)*.007;pitch+=(p.y-old.y)*.007;schedule()}
  }else if(e.pointerType!=='touch'){
    hovered=findPoint(p.x,p.y);const t=$('tip');t.hidden=!hovered;
    canvas.style.cursor=hovered?'pointer':'grab';
    if(hovered){
      const c=hovered.c;t.textContent=c.title+'\n'+c.kind+' · '+c.date;
      t.style.left=Math.max(6,Math.min(width-t.offsetWidth-10,p.x+15))+'px';
      t.style.top=Math.max(8,p.y-t.offsetHeight-12)+'px'
    }
    schedule()
  }
};
canvas.onpointerup=e=>{
  const pt=point(e);pointers.delete(e.pointerId);
  if(start&&!start.drag&&!pointers.size)select(findPoint(pt.x,pt.y)?.c);
  if(!pointers.size)start=null;
  canvas.style.cursor='grab';schedule()
};
canvas.onpointercancel=e=>{pointers.delete(e.pointerId);if(!pointers.size)start=null};
canvas.onpointerleave=()=>{hovered=null;$('tip').hidden=true;schedule()};
function setZoom(z){zoom=Math.min(3.5,Math.max(.5,z));$('zoom').textContent=Math.round(zoom*100)+'%';schedule()}
canvas.addEventListener('wheel',e=>{e.preventDefault();setZoom(zoom*Math.exp(-e.deltaY*.0012))},{passive:false});
$('plus').onclick=()=>setZoom(zoom*1.2);$('minus').onclick=()=>setZoom(zoom/1.2);
$('zoom').onclick=$('reset').onclick=()=>{yaw=pitch=0;setZoom(1)};
$('lines').onclick=()=>{showLines=!showLines;$('lines').classList.toggle('on',showLines);schedule()};
$('labels').onclick=()=>{showNames=!showNames;$('labels').classList.toggle('on',showNames);schedule()};
new ResizeObserver(buildGraph).observe(canvas);
if(live)reload().catch(e=>popup('无法打开资料库',el('p','',e.message)));else initData();
