"""Import only a deliberately selected context archive. No conversation crawling."""
import hashlib
import json
import re
from memory import clean, today, FIELDS, checked_id, validated

LABELS={
    'directory':'工程目录','files':'文件','preferred_blender_file':'首选工程','original_blender_file':'原始工程',
    'sharing_archive':'分享包','project_archive':'工程包','local_gallery':'本地图集','note':'备注','name':'名称',
    'current_resolution':'当前分辨率','image_count':'图像数量','original_resolution':'旧分辨率','method':'制作方式',
    'render_engine':'渲染器','camera_type':'相机','camera':'机位','rooms':'房间','samples':'采样',
    'estimated_progress_percent':'预计进度（%）','estimated_completed_images':'已渲染约','planned_images':'计划帧数',
    'progress_note':'进度说明','video_complete':'成片已完成','render_directory':'帧目录',
    'main_file':'主文件','object_count':'物体总数','coverage':'范围','remaining_quality_issues':'待改进',
    'video_file':'成片文件','disclosure_required':'交付说明','public_url':'公开链接','title':'标题',
    'latest_hd_checkout':'高清源码','latest_hd_dist':'高清发布目录','latest_archive':'最新打包',
    'latest_publish_china_time':'发布时间（中国）','latest_hd_commit':'高清版本','status':'状态',
    'features':'特点','style':'风格','accuracy_note':'精度说明','limitations':'限制','verified':'已检查',
    'optimization':'优化','ideas':'候选方案','steps':'步骤','avoid':'避免','version':'版本',
    'executable':'程序位置','available_workflows':'工作方式','os':'操作系统','workspace':'工作目录',
    'communication':'沟通','preferred_language':'语言','quality_priorities':'质量偏好','preferences':'偏好',
    'daily_answers':'日常回答','technical_answers':'技术回答','working_style':'协作方式','priority':'优先级',
    'cpu_rendering':'CPU 渲染','gpu_preference':'显卡偏好','integrated_gpu_cycles_support':'核显兼容性',
    'type':'类型','duration_seconds':'时长（秒）','target_resolution':'目标分辨率','target_fps':'目标帧率',
    'deliverables':'交付物','objective':'目标','progress':'进度','scene':'场景','audio':'声音','review':'审片',
    'approved_lightweight_pipeline':'轻量渲染','design':'设计','gallery':'图集','interaction':'交互',
    'native_resolution':'原生分辨率','native_fps':'原生帧率','output_resolution':'输出分辨率','output_fps':'输出帧率',
    'files':'文件','views':'视角','reference_urls':'参考资料','software':'软件','hardware':'硬件','blender':'Blender',
    'total_rerendered_images':'重新渲染','total_image_bytes':'素材字节数','website_structure':'站点结构',
    'future_update_instructions':'更新说明','local_paths':'目录','summary':'摘要','description':'说明',
    'continuity':'延续项目','execution':'执行习惯','resource_management':'资源管理','delivery':'交付偏好'
}
SKIP=re.compile(r'(password|token|secret|credential|api[_-]?key|^auth|cookie|command|proxy|network|^resume_prompt$|密码|口令|密钥)', re.I)

def lines(value,depth=0):
    if depth>12:
        raise ValueError('存档层次过深')
    if isinstance(value,dict):
        parts=[]
        for key,x in value.items():
            if SKIP.search(key):
                continue
            s=lines(x,depth+1)
            if s:
                label=LABELS.get(key,key)
                parts.append(label+('\n  '+s.replace('\n','\n  ') if '\n' in s else ' · '+s))
        return '\n'.join(parts)
    if isinstance(value,list):
        if all(isinstance(v,(int,float)) for v in value):
            return ' × '.join(map(str,value))
        return '\n'.join('• '+lines(v,depth+1) for v in value)
    if isinstance(value,bool):
        return '是' if value else '否'
    return str(value).strip() if value is not None else ''

def state(value):
    s=str(value)
    if any(k in s for k in ('暂停','搁置','paused')): return '暂停'
    if any(k in s for k in ('未完成','进行中','active','in progress')): return '进行中'
    if any(k in s for k in ('已完成','已公开部署','已上线','已部署','completed')): return '已完成'
    if '候选' in s: return '候选'
    return '待核实'

def pick(obj,keys):
    return {k:obj[k] for k in keys.split() if k in obj}

def parse(path):
    if path.stat().st_size>8_000_000:
        raise ValueError('单次存档上限为 8 MB')
    a=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(a,dict) or a.get('format')!='LLM_CONTEXT_ARCHIVE' or str(a.get('version')) not in ('1','1.0'):
        raise ValueError('需要 LLM_CONTEXT_ARCHIVE 1.0 JSON')
    day=a.get('archive_date') or today()
    items=[]
    if 'memory_cards' in a:
        cards=a['memory_cards']
        if not isinstance(cards,list) or not cards:
            raise ValueError('没有可导入的记忆卡')
        for entry in cards:
            if not isinstance(entry,dict) or set(entry)!=set(FIELDS)|{'id'}:
                raise ValueError('星笺交接卡格式不完整')
            items.append((checked_id(entry['id']),validated({k:entry[k] for k in FIELDS})))
        if len({i[0] for i in items})!=len(items):
            raise ValueError('星笺交接卡编号重复')
        return items
    def add(title,value,project='通用',kind='资料',status='记录',tags=(),pinned=False,slot=''):
        body=lines(value)
        if not body: return
        if len(body)>12000: raise ValueError('内容过长，请拆分存档章节 '+title)
        seed=json.dumps([day,project,title,slot,body],ensure_ascii=False)
        key='a-'+hashlib.sha256(seed.encode()).hexdigest()[:18]
        items.append((key,dict(title=title,body=body,project=project,kind=kind,status=status,
                              tags=list(tags),date=day,pinned=pinned,source='上下文存档 · '+day+'（存档日期）')))
    profile=a.get('user_profile',{})
    add('协作偏好',pick(profile,'preferred_language communication') or profile,kind='偏好',tags=['协作'],pinned=True)
    add('视觉与交付偏好',profile.get('quality_priorities'),kind='偏好',tags=['交付','渲染'])
    for k,v in a.get('operating_guidelines',{}).items():
        add(LABELS.get(k,k),v,kind='偏好',tags=['协作'])
    env=a.get('environment',{})
    add('工作环境',pick(env,'os shell workspace blender') or env,tags=['Blender','工具'])
    add('硬件与渲染',env.get('hardware'),tags=['Blender','渲染'])
    add('建模与发布工具',env.get('software'),tags=['Sculta','工具'])
    add('协作工具',env.get('collaboration'),tags=['协作'])
    names={}
    for key,p in a.get('projects',{}).items():
        name=clean(p.get('name',key),'项目',60)
        names[key]=name
        info=pick(p,'status priority directory description summary')
        if isinstance(p.get('progress'),dict):
            info.update(pick(p['progress'],'estimated_progress_percent estimated_completed_images planned_images progress_note'))
        elif p.get('progress'):
            info['progress']=p['progress']
        info.update(pick(p.get('files',{}) if isinstance(p.get('files'),dict) else {},'preferred_blender_file'))
        web=p.get('website',{})
        info.update(pick(web,'public_url latest_publish_china_time'))
        add(name,info or p,name,'项目',state(p.get('status')),['项目进度'],True)
        for field,title,tags in [
            ('objective','目标与交付物',['交付']),('scene','场景结构',['Blender']),('audio','声音素材',['音频']),
            ('review','审片记录',['审片']),('approved_lightweight_pipeline','渲染方案',['渲染','交付']),
            ('progress','渲染进度',['渲染']),('resume_instructions','续作注意事项',['渲染','交付']),
            ('design','设计说明',['设计']),('files','工程与文件',['Blender','建模']),('gallery','图集与视角',['导览'])]:
            if field=='progress' and not isinstance(p.get(field),dict):
                continue
            if field=='progress' and 'render_directory' not in p[field]:
                title,tags='项目进度',['项目进度']
            if field in p:
                add(title,p[field],name,'决定' if field in ('approved_lightweight_pipeline','resume_instructions') else '资料',
                    state(p.get('status')) if field in ('progress','resume_instructions') else '记录',tags)
        for field,title in [('exterior','屋外环绕'),('interior','室内全景'),('interaction','导览交互'),('hd_upgrade','高清升级')]:
            section=p.get('panorama',{}).get(field)
            add(title,section,name,tags=['导览','WebGL' if field in ('interaction','hd_upgrade') else '渲染'])
        if web:
            add('网站发布记录',pick(web,'title public_url provider project_id deployment_status latest_hd_commit latest_version_id latest_deployment_id latest_publish_china_time'),name,tags=['导览','Sites'])
            add('站点目录与源码',pick(web,'local_paths website_structure'),name,tags=['导览','Sites'])
            add('网站更新约定',web.get('future_update_instructions'),name,'决定',tags=['Sites','交付'])
        add('候选改进',p.get('possible_future_improvements'),name,'资料','候选',['规划'])
        known='name status priority directory description summary objective scene audio review approved_lightweight_pipeline progress resume_instructions design files gallery panorama website possible_future_improvements currently_primary_project source_reference modeling_tools'.split()
        add('补充记录',{k:v for k,v in p.items() if k not in known},name)
    for i,h in enumerate(a.get('conversation_history_compressed',[]),1):
        if not isinstance(h,dict): continue
        topic=h.get('topic') or '历史片段'
        body=h.get('summary') or ''
        project=h.get('project') or '通用'
        add(f'{i:02d} · {topic}',body,project,'日志',tags=['历史'],slot=str(i))
    if not items:
        raise ValueError('没有识别到项目、偏好、环境或历史记录')
    return items
