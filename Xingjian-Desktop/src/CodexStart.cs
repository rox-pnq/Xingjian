using System;
using System.Diagnostics;
using System.Windows.Forms;
using System.Threading;
using Microsoft.Win32;

namespace Xingjian {
 internal static class CodexStart {
    const string Key=@"Software\Microsoft\Windows\CurrentVersion\Run";
    const string Value="Xingjian.CodexStart";
    static string Command { get{return "\""+Application.ExecutablePath+"\" --watch-codex";} }
    static bool simulated;
    internal static bool Enabled {
        get {
            if(Program.Test)return simulated;
            using(var k=Registry.CurrentUser.OpenSubKey(Key))
                return k!=null&&String.Equals(k.GetValue(Value) as string,Command,StringComparison.OrdinalIgnoreCase);
        }
    }
    internal static void Set(bool on){
        if(Program.Test){simulated=on;return;}
        using(var k=Registry.CurrentUser.CreateSubKey(Key)){
            object previous=k.GetValue(Value);
            if(on){
                k.SetValue(Value,Command);
                try{Process.Start(Application.ExecutablePath,"--watch-codex");}
                catch{if(previous==null)k.DeleteValue(Value,false);else k.SetValue(Value,previous);throw;}
            }else if(Enabled)k.DeleteValue(Value,false);
        }
    }
    internal static bool Desktop(string path){
        if(String.IsNullOrEmpty(path))return false;
        return path.IndexOf(@"\OpenAI.Codex_",StringComparison.OrdinalIgnoreCase)>=0 &&
            (path.EndsWith(@"\app\ChatGPT.exe",StringComparison.OrdinalIgnoreCase)||
             path.EndsWith(@"\app\Codex.exe",StringComparison.OrdinalIgnoreCase));
    }
    internal static bool Running(){
        int session;
        using(var self=Process.GetCurrentProcess())session=self.SessionId;
        foreach(string name in new[]{"ChatGPT","Codex"}){
            bool found=false;
            foreach(var p in Process.GetProcessesByName(name))using(p){
                try{if(!found&&p.SessionId==session&&Desktop(p.MainModule.FileName))found=true;}
                catch(System.ComponentModel.Win32Exception){}catch(InvalidOperationException){}
            }
            if(found)return true;
        }
        return false;
    }
    internal static void Watch(){
        bool first;
        using(var gate=new Mutex(true,@"Local\Xingjian.CodexStart.1",out first)){
            if(!first)return;
            bool was=false;
            while(Enabled){
                bool now=Running();
                if(now&&!was&&Enabled){
                    EventWaitHandle live;
                    if(EventWaitHandle.TryOpenExisting(@"Local\Xingjian.StarMap.1",out live))live.Dispose();
                    else using(Process.Start(Application.ExecutablePath,"--from-codex")){}
                }
                was=now;
                Thread.Sleep(3000);
            }
        }
    }
 }
 internal sealed partial class MainWindow {
    void PublishStart(){
        if(ready)Post(new{type="codexStart",enabled=CodexStart.Enabled});
    }
    void ChangeStart(){
        try{CodexStart.Set(!CodexStart.Enabled);PublishStart();}
        catch(Exception e){MessageBox.Show("无法更改跟随启动设置。\r\n"+e.Message,"星笺");}
    }
 }
}
