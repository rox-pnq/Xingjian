using System;
using System.Drawing;
using System.Windows.Forms;
using System.Runtime.InteropServices;

namespace Xingjian {
    sealed class Widget : Form {
        const int WS_EX_LAYERED=0x80000, WS_EX_TOOLWINDOW=0x80, WS_EX_NOACTIVATE=0x08000000;
        [StructLayout(LayoutKind.Sequential,Pack=1)]
        struct Blend {public byte Op,Flags,Alpha,Format;}
        [DllImport("user32.dll",SetLastError=true)]
        static extern bool UpdateLayeredWindow(IntPtr wnd,IntPtr screen,ref Point target,ref Size size,IntPtr source,ref Point origin,int key,ref Blend blend,int flags);
        [DllImport("gdi32.dll")]static extern IntPtr CreateCompatibleDC(IntPtr dc);
        [DllImport("gdi32.dll")]static extern bool DeleteDC(IntPtr dc);
        [DllImport("gdi32.dll")]static extern IntPtr SelectObject(IntPtr dc,IntPtr obj);
        [DllImport("gdi32.dll")]static extern bool DeleteObject(IntPtr obj);
        protected override bool ShowWithoutActivation{get{return true;}}
        protected override CreateParams CreateParams{
            get{var p=base.CreateParams;p.ExStyle|=WS_EX_LAYERED|WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE;return p;}
        }
        Point anchor,home;
        bool pressed,drag,hover;
        public Action Open,SavePosition;
        ToolTip tip;
        public Widget(ContextMenuStrip menu){
            FormBorderStyle=FormBorderStyle.None;
            Text="星笺 · 桌面挂件";
            StartPosition=FormStartPosition.Manual;
            AutoScaleMode=AutoScaleMode.None;
            ShowInTaskbar=false;TopMost=true;
            Cursor=Cursors.Hand;
            ContextMenuStrip=menu;
            tip=new ToolTip(){ShowAlways=true,InitialDelay=500,AutoPopDelay=3000};
            tip.SetToolTip(this,"星笺  ·  单击打开，拖动移位，右键设置");
        }
        public static Point Clamp(Point location,Size size){
            var r=Screen.FromPoint(new Point(location.X+size.Width/2,location.Y+size.Height/2)).WorkingArea;
            return new Point(Math.Max(r.Left,Math.Min(r.Right-size.Width,location.X)),
                             Math.Max(r.Top,Math.Min(r.Bottom-size.Height,location.Y)));
        }
        public void Place(int logicalSize,Point? saved){
            int pixels=Program.Px(logicalSize);
            Size=new Size(pixels,pixels);
            var r=Screen.PrimaryScreen.WorkingArea;
            var fallback=new Point(r.Right-pixels-Program.Px(18),r.Top+(int)(r.Height*0.23));
            Location=Clamp(saved??fallback,Size);
            if(IsHandleCreated)Render();
        }
        public void Render(){
            if(!IsHandleCreated||IsDisposed)return;
            using(var image=Art.Planet(Width,hover,false)){
                var hbm=image.GetHbitmap(Color.FromArgb(0));
                var src=CreateCompatibleDC(IntPtr.Zero);
                var old=SelectObject(src,hbm);
                try{
                    var point=Location;var bounds=Size;var origin=Point.Empty;
                    var blend=new Blend{Alpha=255,Format=1};
                    if(!UpdateLayeredWindow(Handle,IntPtr.Zero,ref point,ref bounds,src,ref origin,0,ref blend,2))
                        throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
                }finally{SelectObject(src,old);DeleteObject(hbm);DeleteDC(src);}
            }
        }
        protected override void OnShown(EventArgs e){base.OnShown(e);Render();}
        protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);hover=true;Render();}
        protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);hover=false;Render();}
        protected override void OnMouseDown(MouseEventArgs e){
            base.OnMouseDown(e);
            if(e.Button!=MouseButtons.Left)return;
            anchor=Cursor.Position;home=Location;pressed=true;drag=false;Capture=true;
        }
        protected override void OnMouseMove(MouseEventArgs e){
            base.OnMouseMove(e);if(!pressed)return;
            var p=Cursor.Position;int x=p.X-anchor.X,y=p.Y-anchor.Y;
            if(!drag&&Math.Abs(x)+Math.Abs(y)<Program.Px(4))return;
            drag=true;Cursor=Cursors.SizeAll;Location=Clamp(new Point(home.X+x,home.Y+y),Size);
        }
        protected override void OnMouseUp(MouseEventArgs e){
            base.OnMouseUp(e);
            if(!pressed||e.Button!=MouseButtons.Left)return;
            pressed=false;Capture=false;Cursor=Cursors.Hand;
            if(drag)SavePosition();else Open();
        }
        protected override void Dispose(bool disposing){if(disposing&&tip!=null)tip.Dispose();base.Dispose(disposing);}
    }
}
