using System;
using System.IO;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Collections.Generic;
using System.Windows.Forms;
using System.Drawing;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace Xingjian {
    internal sealed partial class MainWindow {
        const string Origin="https://xingjian.localhost/index.html";
        WebView2 web;
        Process worker;
        bool ready;
        DateTime lastStamp;
        Timer monitor;
        Timer testTimer;
        void StartBridge(){
            var child=new Process();
            child.StartInfo=new ProcessStartInfo{
                FileName=Path.Combine(Program.Base,@"runtime\python.exe"),
                Arguments="-I -B \""+Path.Combine(Program.Base,@"core\bridge.py")+"\" \""+Program.Vault.TrimEnd('\\')+"\"",
                CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=Program.Base,
                RedirectStandardInput=true,RedirectStandardError=true,RedirectStandardOutput=true,
                StandardOutputEncoding=Program.UTF8,StandardErrorEncoding=Program.UTF8
            };
            if(Program.Test)child.StartInfo.EnvironmentVariables["USERPROFILE"]=Path.GetFullPath(Path.Combine(Program.Base,@"..\build\qa-harvest"));
            child.OutputDataReceived+=(s,e)=>{
                if(String.IsNullOrEmpty(e.Data)||exiting)return;
                try{
                    BeginInvoke((Action)(()=>{
                        if(!exiting&&web!=null&&web.CoreWebView2!=null&&child==worker)
                            web.CoreWebView2.PostWebMessageAsJson(e.Data);
                    }));
                }catch(InvalidOperationException){}
            };
            child.ErrorDataReceived+=(s,e)=>{if(e.Data!=null)Program.Note(e.Data);};
            child.EnableRaisingEvents=true;
            child.Exited+=(s,e)=>{
                if(exiting)return;
                try{BeginInvoke((Action)(()=>{
                    if(child==worker&&!exiting){
                        ready=false;
                        Post(new{type="toast",text="资料库进程已停止。请从托盘退出并重新打开星笺。"});
                    }
                }));}catch(InvalidOperationException){}
            };
            worker=child;child.Start();child.BeginOutputReadLine();child.BeginErrorReadLine();
        }
        void StopUI(){
            if(monitor!=null)monitor.Stop();
            if(testTimer!=null)testTimer.Stop();
            if(worker!=null){
                try{
                    worker.StandardInput.Close();
                    worker.WaitForExit(2000);
                }catch(InvalidOperationException){}catch(IOException){}
                worker.Dispose();worker=null;
            }
            if(web!=null)web.Dispose();
        }
        void CheckUpdates(bool force){
            if(!ready||!Visible||exiting||WindowState==FormWindowState.Minimized)return;
            try{
                var stamp=File.GetLastWriteTimeUtc(Path.Combine(Program.Vault,"memory.sqlite3"));
                if(force||lastStamp!=stamp){lastStamp=stamp;Post(new{type="changed"});}
            }catch(IOException){}
        }
        void Post(object payload){
            if(web!=null&&!exiting&&web.CoreWebView2!=null)
                web.CoreWebView2.PostWebMessageAsJson(Program.Json.Serialize(payload));
        }
        void Export(string name,string text){
            string ext=Path.GetExtension(name).ToLowerInvariant();
            if(ext!=".json"&&ext!=".md")return;
            using(var dlg=new SaveFileDialog()){
                dlg.Filter=ext==".json"?"JSON 文档|*.json":"Markdown 文档|*.md";
                dlg.FileName=Path.GetFileName(name);
                dlg.DefaultExt=ext.Substring(1);dlg.OverwritePrompt=true;dlg.AddExtension=true;
                dlg.Title="导出星笺 · 文件可能含有私人记忆";dlg.RestoreDirectory=true;
                if(dlg.ShowDialog(this)!=DialogResult.OK)return;
                if(!String.Equals(Path.GetExtension(dlg.FileName),ext,StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("请使用 "+ext+" 扩展名。");
                File.WriteAllText(dlg.FileName,text,Program.UTF8);
                Post(new{type="toast",text="已导出文件"});
            }
        }
        void OnMessage(object sender,CoreWebView2WebMessageReceivedEventArgs args){
            if(args.Source!=Origin||exiting)return;
            string raw=args.TryGetWebMessageAsString();
            if(String.IsNullOrEmpty(raw))return;
            BeginInvoke((Action)(()=>Receive(raw)));
        }
        void Receive(string raw){
            if(exiting)return;
            try{
                if(raw[0]!='!'){
                    if(raw.Length>17000000||raw.Contains("\n")||raw.Contains("\r"))throw new InvalidOperationException("请求过长或格式无效");
                    if(worker==null||worker.HasExited)throw new InvalidOperationException("资料库连接已断开");
                    byte[] line=Program.UTF8.GetBytes(raw+"\n");
                    var sink=worker.StandardInput.BaseStream;
                    sink.Write(line,0,line.Length);sink.Flush();return;
                }
                var msg=Program.Json.Deserialize<Dictionary<string,object>>(raw.Substring(1));
                switch((string)msg["action"]){
                    case "ready":
                        ready=true;Program.Note("UI ready, cards = "+msg["count"]);
                        splash.Visible=false;web.BringToFront();
                        ShowWidget();PublishStart();
                        if(newRequested){newRequested=false;Post(new{type="new"});}
                        if(Program.Test)RunTest();
                        break;
                    case "codexStart":ChangeStart();break;
                    case "widget":ToggleWidget();break;
                    case "folder":Folder();break;
                    case "import":
                        using(var dlg=new OpenFileDialog()){
                            dlg.Filter="星笺存档与交接文件|*.json;*.txt";
                            dlg.Title="导入前将显示预览";dlg.RestoreDirectory=true;
                            if(dlg.ShowDialog(this)==DialogResult.OK){
                                if(new FileInfo(dlg.FileName).Length>8000000)throw new Exception("存档不能超过 8 MB");
                                Post(new{type="import",name=Path.GetFileName(dlg.FileName),text=File.ReadAllText(dlg.FileName,Program.UTF8)});
                            }
                        }break;
                    case "export":Export((string)msg["name"],(string)msg["content"]);break;
                    case "copy":
                        Clipboard.SetText((string)msg["text"]);
                        Post(new{type="toast",text="已复制记忆"});break;
                }
            }catch(Exception ex){
                Program.Note(ex.ToString());
                Post(new{type="toast",text="操作失败 · "+ex.Message});
            }
        }
        async Task StartUI(){
            Program.Note("Starting WebView2");
            if(Program.Test){
                testTimer=new Timer{Interval=35000};
                testTimer.Tick+=(s,e)=>{Program.Note("FAIL timeout");Program.ExitCode=1;Quit();};testTimer.Start();
            }
            StartBridge();
            web=new WebView2{Dock=DockStyle.Fill,DefaultBackgroundColor=BackColor,AllowExternalDrop=false};
            Controls.Add(web);
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Program.Home,"WebView2"));
            if(exiting)return;
            await web.EnsureCoreWebView2Async(env);
            if(exiting)return;
            var core=web.CoreWebView2;
            Program.Note("WebView2 "+env.BrowserVersionString);
            core.Settings.AreDevToolsEnabled=false;
            core.Settings.AreDefaultContextMenusEnabled=false;
            core.Settings.AreBrowserAcceleratorKeysEnabled=false;
            core.Settings.IsStatusBarEnabled=false;
            core.Settings.IsWebMessageEnabled=true;
            core.Settings.IsPasswordAutosaveEnabled=false;
            core.Settings.IsGeneralAutofillEnabled=false;
            core.Settings.IsZoomControlEnabled=false;
            core.NavigationStarting+=(s,e)=>{if(e.Uri!=Origin)e.Cancel=true;};
            core.NewWindowRequested+=(s,e)=>{
                e.Handled=true;Uri uri;
                if(e.IsUserInitiated&&Uri.TryCreate(e.Uri,UriKind.Absolute,out uri)&&uri.Scheme==Uri.UriSchemeHttps){
                    try{Process.Start(new ProcessStartInfo{FileName=uri.AbsoluteUri,UseShellExecute=true});}catch{Post(new{type="toast",text="无法打开链接"});}
                }
            };
            core.DownloadStarting+=(s,e)=>{e.Cancel=true;};
            core.PermissionRequested+=(s,e)=>{e.State=CoreWebView2PermissionState.Deny;};
            core.WebMessageReceived+=OnMessage;
            core.NavigationCompleted+=(s,e)=>{
                if(!e.IsSuccess){Program.Note("FAIL "+e.WebErrorStatus);splash.Text="无法打开星图 · "+e.WebErrorStatus;}
            };
            core.SetVirtualHostNameToFolderMapping("xingjian.localhost",Path.Combine(Program.Base,"ui"),CoreWebView2HostResourceAccessKind.DenyCors);
            core.Navigate(Origin);
            monitor=new Timer{Interval=2300};monitor.Tick+=(s,e)=>CheckUpdates(false);monitor.Start();
        }
        async void RunTest(){
            try{
                await Task.Delay(200);
                if(Program.Quiet){
                    if(Visible)throw new Exception("background window visible");
                    Program.Note("PASS hidden startup; Codex desktop detected = "+CodexStart.Running());
                    BringUp();await Task.Delay(300);
                }
                if(!widget.Visible)throw new Exception("widget missing");
                Program.Note("Widget visible "+widget.Bounds);
                using(var icon=Art.Planet(156,false,false))icon.Save(Path.Combine(Program.Home,"planet.png"),System.Drawing.Imaging.ImageFormat.Png);
                var core=web.CoreWebView2;
                await core.ExecuteScriptAsync(@"window.qa='running'; (async()=>{
                    desktopHelp();
                    const sw=document.getElementById('codexStart');
                    for(const wanted of ['true','false']){
                        sw.click();
                        for(let k=0;k<40&&sw.getAttribute('aria-checked')!==wanted;k++)await new Promise(r=>setTimeout(r,50));
                        if(sw.getAttribute('aria-checked')!==wanted)throw Error('codexStart toggle');
                    }
                    document.getElementById('modal').close();
                    const sample={title:'独立窗口测试',project:'星海',kind:'项目',status:'已完成',body:'测试资料 ⚡',pinned:true,tags:['桌面']};
                    const first=await api('save',{card:sample});
                    const id=first.id;
                    const update=await api('save',{id,expected_version:1,card:{...sample,body:'修改成功'}});
                    await api('restore',{id,expected_version:2,version:1});
                    const old=await api('read',{id});
                    if(old.history.length!==3||old.card.body!==sample.body)throw Error('restore');
                    await api('archive',{id,expected_version:3,archived:true});
                    await api('archive',{id,expected_version:4,archived:false});
                    for(let i=1;i<=16;i++)await api('save',{card:{...sample,kind:'资料',title:'观测记录 '+i,project:['星海','作品集','通用'][i%3],pinned:false}});
                    await reload(id);
                    if(state.cards.length!==17)throw Error('count');
                    const snapshot=await api('backup');
                    if(snapshot.entries.length!==21)throw Error('backup');
                    const packet={format:'LLM_CONTEXT_ARCHIVE',version:'1.0',projects:{sky:{name:'预览测试',status:'暂停'}}};
                    const preview=await api('preview',{text:JSON.stringify(packet)});
                    if(preview.new!==1||(await api('list')).cards.length!==17)throw Error('import preview');
                    await api('commit');
                    if((await api('list')).cards.length!==18)throw Error('import');
                    const repeat=await api('preview',{text:JSON.stringify(packet)});
                    if(repeat.skipped!==1)throw Error('duplicate');
                    await api('discard');await reload(id);
                    document.querySelector('[data-tab=list]').click();
                    if(document.querySelectorAll('.card').length!==18)throw Error('list');
                    document.querySelector('[data-tab=time]').click();
                    document.querySelector('[data-tab=map]').click();
                    $('add').click();
                    if(!$('modal').open)throw Error('form');
                    $('dismiss').click();
                    const waitFor=async test=>{for(let n=0;n<100;n++){if(test())return;await new Promise(r=>setTimeout(r,35))}throw Error('pick timeout '+$('modalBody').innerText.slice(0,90))};
                    $('pickSource').click();
                    await waitFor(()=>$('pickBind'));
                    if($('pickSelect').options.length!==1)throw Error('source index');
                    $('pickBind').click();
                    await waitFor(()=>!$('modal').open&&picking.id);
                    $('pickPreview').click();
                    await waitFor(()=>!pickBusy);
                    if(!$('modal').open||!document.querySelector('.pickSample')||(await api('list')).cards.length!==18)throw Error('preview changed data');
                    $('dismiss').click();
                    $('pickAll').click();await waitFor(()=>!pickBusy);
                    if(state.cards.length!==19||$('pickMore').disabled||current.status!=='待核实')throw Error('pick all '+$('modalBody').innerText.slice(0,90));
                    $('pickAll').click();await waitFor(()=>!pickBusy);
                    $('pickMore').click();await waitFor(()=>!pickBusy);
                    if((await api('list')).cards.length!==19||$('modal').open)throw Error('duplicate');
                    for(const k of ['pickMore','pickAll','pickSource','pickPreview']){
                        const b=$(k).getBoundingClientRect();if(!b.height||b.x<0||b.right>innerWidth)throw Error('pick layout '+k);
                    }
                    window.qa='ok';
                })().catch(e=>window.qa='error '+e.message);");
                for(int i=0;i<70;i++){
                    await Task.Delay(180);
                    string value=await core.ExecuteScriptAsync("window.qa");
                    if(value=="\"ok\"")break;
                    if(value.Contains("error")||i==69)throw new Exception("UI test "+value);
                }
                Program.Note("PASS create, update, restore, read, archive, unarchive, reload, list, timeline, form, backup, import preview, import, dedup");
                Program.Note("PASS choose local thread, preview, pick, replay, incremental, toolbar");
                await Task.Delay(400);
                using(var f=File.Create(Path.Combine(Program.Home,"window.png")))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
                ToggleWidget();if(widget.Visible)throw new Exception("hide widget");
                ToggleWidget();ResizeWidget(46);ResizeWidget(64);
                Close();
                if(Visible||!widget.Visible)throw new Exception("close to tray");
                widget.Open();
                if(!Visible)throw new Exception("reopen");
                Program.Note("PASS widget, resize, close to tray, reopen");
                Program.Note("PASS all");
            }catch(Exception e){Program.Failure(e);}
            Quit();
        }
    }
}
