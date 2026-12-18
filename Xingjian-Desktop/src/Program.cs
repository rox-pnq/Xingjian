using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Reflection;

[assembly:AssemblyTitle("星笺 · 项目记忆")]
[assembly:AssemblyProduct("星笺桌面版")]
[assembly:AssemblyDescription("本地记忆星图和桌面挂件")]
[assembly:AssemblyVersion("1.2.1.0")]
[assembly:AssemblyFileVersion("1.2.1.0")]

namespace Xingjian {
    internal static class Program {
        public static readonly string Base=AppDomain.CurrentDomain.BaseDirectory;
        public static readonly UTF8Encoding UTF8=new UTF8Encoding(false);
        public static readonly JavaScriptSerializer Json=new JavaScriptSerializer(){MaxJsonLength=134217728};
        public static string Home,Vault,Report;
        public static bool Test,Quiet;
        static double scale=1;
        public static int Px(int logical){return (int)Math.Round(logical*scale);}
        public static int ExitCode;
        [DllImport("user32.dll")]static extern void SetProcessDPIAware();
        [DllImport("shell32.dll",CharSet=CharSet.Unicode)]static extern int SetCurrentProcessExplicitAppUserModelID(string name);
        public static void Note(string msg){
            if(!Test)return;
            try{File.AppendAllText(Report,DateTime.Now.ToString("HH:mm:ss")+" "+msg+"\r\n",UTF8);}catch{}
        }
        public static void Failure(Exception e){
            ExitCode=1;
            Note(e.ToString());
            if(!Test)MessageBox.Show("星笺遇到了问题。\r\n\r\n"+e.Message,"星笺",MessageBoxButtons.OK,MessageBoxIcon.Error);
        }
        // The Windows packaged host can virtualize LocalAppData. An explicit
        // per-user binding outside it is shared with Explorer launches.
        internal static string ResolveVault(string profile,string home,string folder,bool installed){
            string shared=Path.Combine(profile,".xingjian","资料库位置.txt");
            string legacy=Path.Combine(installed?home:folder,"资料库位置.txt");
            string config=installed&&File.Exists(shared)?shared:legacy;
            if(!File.Exists(config))return Path.Combine(installed?home:folder,"Data");
            string path=File.ReadAllText(config,UTF8).Trim();
            if(!Path.IsPathRooted(path))throw new Exception("请在 "+config+" 中填写完整目录路径。");
            string full=Path.GetFullPath(path);
            if(!File.Exists(Path.Combine(full,"memory.sqlite3")))throw new Exception("没有找到已绑定的资料库，请检查磁盘和 "+config+"。");
            return full;
        }
        [STAThread] static int Main(string[] args){
            try{
                if(args.Length==1&&args[0]=="--watch-codex"){
                    try{CodexStart.Watch();return 0;}catch{return 1;}
                }
                Quiet=args.Length==1&&args[0]=="--from-codex";
                if(Quiet&&!CodexStart.Enabled)return 0;
                SetProcessDPIAware();SetCurrentProcessExplicitAppUserModelID("Xingjian.Desktop");
                Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
                using(var g=Graphics.FromHwnd(IntPtr.Zero))scale=Math.Max(1,g.DpiX/96.0);
                Test=Array.IndexOf(args,"--test")>=0;
                if(Test&&Array.IndexOf(args,"--quiet-test")>=0)Quiet=true;
                Home=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Xingjian");
                if(Test){
                    Home=Path.GetFullPath(Path.Combine(Base,@"..\build\test-"+Guid.NewGuid().ToString("N")));
                    Report=Path.GetFullPath(Path.Combine(Base,@"..\build\last-test.txt"));
                    File.WriteAllText(Report,Home+"\r\n",UTF8);
                }
                Directory.CreateDirectory(Home);
                string installed=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Programs\Xingjian");
                bool local=String.Equals(Base.TrimEnd('\\'),installed,StringComparison.OrdinalIgnoreCase);
                Vault=Test?Path.Combine(Home,"TestVault"):ResolveVault(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),Home,Base,local);
                string name=Test?"Xingjian.Test."+Guid.NewGuid().ToString("N"):"Xingjian.StarMap.1";
                bool first;
                using(var signal=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\"+name,out first)){
                    if(!first){if(!Quiet)signal.Set();return 0;}
                    Application.ThreadException+=(s,e)=>Failure(e.Exception);
                    using(var main=new MainWindow()){
                        var handle=main.Handle;
                        var listener=ThreadPool.RegisterWaitForSingleObject(signal,(state,dead)=>{
                            try{main.BeginInvoke((Action)main.BringUp);}catch(InvalidOperationException){}
                        },null,Timeout.Infinite,false);
                        try{
                            if(Quiet){
                                main.FormClosed+=(s,e)=>Application.ExitThread();
                                main.BeginInvoke((Action)main.StartHidden);
                                Application.Run();
                            }else Application.Run(main);
                        }
                        finally{listener.Unregister(null);}
                    }
                }
            }catch(Exception e){Failure(e);}
            return ExitCode;
        }
    }

    public class Preferences{
        public bool Enabled=true;
        public int Diameter=64;
        public int? X,Y;
        public int W,H;
        public bool Maximized;
    }

    internal sealed partial class MainWindow : Form {
        readonly string prefFile=Path.Combine(Program.Home,"桌面设置.json");
        Preferences prefs=new Preferences();
        Widget widget;
        NotifyIcon tray;
        ContextMenuStrip menu;
        ToolStripMenuItem toggle;
        ToolStripMenuItem[] choices;
        int[] diameters={46,64,86};
        bool exiting;
        bool newRequested;
        Label splash;
        [DllImport("dwmapi.dll")]static extern int DwmSetWindowAttribute(IntPtr h,int attr,ref int value,int len);

        public MainWindow(){
            if(File.Exists(prefFile)){
                try{prefs=Program.Json.Deserialize<Preferences>(File.ReadAllText(prefFile,Program.UTF8))??new Preferences();}catch{}
            }
            if(Array.IndexOf(diameters,prefs.Diameter)<0)prefs.Diameter=64;
            Text="星笺 · 项目记忆";
            Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            StartPosition=FormStartPosition.CenterScreen;
            AutoScaleMode=AutoScaleMode.None;
            BackColor=Color.FromArgb(8,13,27);
            MinimumSize=new Size(Program.Px(630),Program.Px(460));
            var rect=Screen.PrimaryScreen.WorkingArea;
            int w=(prefs.W>0?prefs.W:Program.Px(1260)),h=(prefs.H>0?prefs.H:Program.Px(800));
            Size=new Size(Math.Min(w,(int)(rect.Width*.93)),Math.Min(h,(int)(rect.Height*.92)));
            if(prefs.Maximized)WindowState=FormWindowState.Maximized;
            splash=new Label{Dock=DockStyle.Fill,ForeColor=Color.FromArgb(191,207,251),Font=new Font("Microsoft YaHei UI",14),TextAlign=ContentAlignment.MiddleCenter,Text="✦  正在打开星笺…"};
            Controls.Add(splash);
            menu=new ContextMenuStrip{ShowImageMargin=false,ShowCheckMargin=true,Font=new Font("Microsoft YaHei UI",10)};
            menu.Items.Add("打开星笺",null,(s,e)=>BringUp());
            menu.Items.Add("拾星 · 已选会话",null,(s,e)=>{BringUp();if(ready)Post(new{type="harvest",more=false});});
            menu.Items.Add("补星 · 仅新增",null,(s,e)=>{BringUp();if(ready)Post(new{type="harvest",more=true});});
            menu.Items.Add("新建记忆",null,(s,e)=>NewCard());
            menu.Items.Add(new ToolStripSeparator());
            toggle=new ToolStripMenuItem("显示桌面挂件",null,(s,e)=>ToggleWidget());
            menu.Items.Add(toggle);
            var autoStart=new ToolStripMenuItem("跟随 Codex 启动",null,(s,e)=>ChangeStart());
            menu.Items.Add(autoStart);
            menu.Opening+=(s,e)=>autoStart.Checked=CodexStart.Enabled;
            var sizeMenu=new ToolStripMenuItem("挂件大小");
            choices=new ToolStripMenuItem[3];
            string[] labels={"小巧","标准","醒目"};
            for(int i=0;i<3;i++){
                int d=diameters[i];
                var item=new ToolStripMenuItem(labels[i],null,(s,e)=>ResizeWidget(d));
                choices[i]=item;sizeMenu.DropDownItems.Add(item);
            }
            menu.Items.Add(sizeMenu);
            menu.Items.Add("重置挂件位置",null,(s,e)=>{widget.Place(prefs.Diameter,null);prefs.Enabled=true;ShowWidget();SavePrefs();});
            menu.Items.Add("打开资料库文件夹",null,(s,e)=>Folder());
            menu.Items.Add(new ToolStripSeparator());
            menu.Items.Add("退出星笺",null,(s,e)=>Quit());
            menu.Opening+=(s,e)=>{toggle.Checked=prefs.Enabled;for(int i=0;i<3;i++)choices[i].Checked=diameters[i]==prefs.Diameter;};
            tray=new NotifyIcon{Icon=Icon,Text="星笺 · 单击打开，右键设置",ContextMenuStrip=menu,Visible=!Program.Test};
            tray.MouseClick+=(s,e)=>{if(e.Button==MouseButtons.Left)BringUp();};
            widget=new Widget(menu){Open=BringUp,SavePosition=SavePrefs};
            Point? loc=null;
            if(prefs.X.HasValue&&prefs.Y.HasValue)loc=new Point(prefs.X.Value,prefs.Y.Value);
            widget.Place(prefs.Diameter,loc);
            Activated+=(s,e)=>CheckUpdates(true);
        }
        protected override void OnHandleCreated(EventArgs e){
            base.OnHandleCreated(e);
            int dark=1;DwmSetWindowAttribute(Handle,20,ref dark,sizeof(int));
        }
        bool started;
        protected override void OnShown(EventArgs e){
            base.OnShown(e);StartHidden();
        }
        public async void StartHidden(){
            if(started)return;
            started=true;
            try{
                ShowWidget();
                await StartUI();
            }catch(Exception exc){Program.Failure(exc);Quit();}
        }
        public void BringUp(){
            if(exiting)return;
            if(!Visible)Show();
            if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
            Activate();BringToFront();
            if(web!=null)web.Focus();
            CheckUpdates(true);
        }
        void NewCard(){
            BringUp();if(ready)Post(new{type="new"});else newRequested=true;
        }
        void Folder(){
            if(Directory.Exists(Program.Vault))Process.Start(new ProcessStartInfo{FileName=Program.Vault,UseShellExecute=true});
        }
        void ResizeWidget(int size){
            prefs.Diameter=size;widget.Place(size,widget.Location);prefs.Enabled=true;ShowWidget();SavePrefs();
        }
        void ShowWidget(){
            if(prefs.Enabled){widget.Show();widget.Render();}
            else widget.Hide();
            if(ready)Post(new{type="widget",enabled=prefs.Enabled});
        }
        void ToggleWidget(){
            prefs.Enabled=!prefs.Enabled;ShowWidget();SavePrefs();
        }
        void SavePrefs(){
            if(widget==null)return;
            prefs.X=widget.Left;prefs.Y=widget.Top;
            if(WindowState!=FormWindowState.Minimized){
                prefs.Maximized=WindowState==FormWindowState.Maximized;
                var b=prefs.Maximized?RestoreBounds:Bounds;
                prefs.W=b.Width;prefs.H=b.Height;
            }
            try{File.WriteAllText(prefFile,Program.Json.Serialize(prefs),Program.UTF8);}catch(IOException){}
        }
        void Quit(){exiting=true;Close();}
        protected override void OnFormClosing(FormClosingEventArgs e){
            SavePrefs();
            if(!exiting&&e.CloseReason==CloseReason.UserClosing){
                e.Cancel=true;Hide();
                if(!prefs.Enabled)tray.ShowBalloonTip(1600,"星笺","星笺已收到系统托盘，单击星球图标可重新打开。",ToolTipIcon.Info);
                return;
            }
            exiting=true;
            tray.Visible=false;tray.Dispose();
            widget.Dispose();menu.Dispose();
            StopUI();base.OnFormClosing(e);
        }
    }
}
