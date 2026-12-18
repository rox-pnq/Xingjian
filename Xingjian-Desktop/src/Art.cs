using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;

namespace Xingjian {
    internal static class Art {
        static Color C(int r,int g,int b){return Color.FromArgb(r,g,b);}
        static void Glow(Graphics g,float x,float y,float radius,Color c){
            using(var circle=new GraphicsPath()){
                circle.AddEllipse(x-radius,y-radius,2*radius,2*radius);
                using(var b=new PathGradientBrush(circle)){
                    b.CenterPoint=new PointF(x,y);
                    b.CenterColor=c;
                    b.SurroundColors=new Color[]{Color.FromArgb(0,c)};
                    g.FillPath(b,circle);
                }
            }
        }
        static void Glint(Graphics g,float x,float y,float size,Color c){
            var save=g.Save();
            g.TranslateTransform(x,y);g.ScaleTransform(size,size);
            using(var shape=new GraphicsPath()){
                shape.AddBezier(0,-1,.115f,-.28f,.16f,-.15f,.82f,0);
                shape.AddBezier(.82f,0,.16f,.13f,.1f,.27f,0,1);
                shape.AddBezier(0,1,-.11f,.27f,-.16f,.13f,-.82f,0);
                shape.AddBezier(-.82f,0,-.16f,-.15f,-.11f,-.28f,0,-1);
                using(var fill=new SolidBrush(c))g.FillPath(fill,shape);
            }
            g.Restore(save);
        }
        public static Bitmap Planet(int pixels,bool lit,bool icon){
            var img=new Bitmap(pixels,pixels,PixelFormat.Format32bppPArgb);
            using(var g=Graphics.FromImage(img)){
                g.SmoothingMode=SmoothingMode.AntiAlias;
                g.PixelOffsetMode=PixelOffsetMode.HighQuality;
                g.Clear(Color.Transparent);
                g.ScaleTransform(pixels/128f,pixels/128f);
                if(icon){g.TranslateTransform(-5,-5);g.ScaleTransform(1.08f,1.08f);}
                Glow(g,64,68,61,Color.FromArgb(190,4,8,34));
                Glow(g,64,65,62,Color.FromArgb(lit?240:138,89,107,247));
                var orbit=g.Save();g.TranslateTransform(64,64);g.RotateTransform(-29);
                using(var pen=new Pen(C(154,183,252),3.4f))g.DrawArc(pen,-60,-17,120,34,180,180);
                g.Restore(orbit);
                using(var b=new LinearGradientBrush(new PointF(42,19),new PointF(91,112),C(67,225,254),C(110,61,232))){
                    var cb=new ColorBlend();
                    cb.Positions=new float[]{0,.23f,.53f,.8f,1};
                    cb.Colors=new Color[]{C(145,247,254),C(75,163,254),C(76,70,204),C(89,32,167),C(201,135,255)};
                    b.InterpolationColors=cb;
                    g.FillEllipse(b,20,20,88,88);
                }
                Glow(g,45,39,27,Color.FromArgb(135,190,255,255));
                Glow(g,75,85,28,Color.FromArgb(120,239,110,255));
                using(var pen=new Pen(Color.FromArgb(197,194,226,255),1.6f))g.DrawEllipse(pen,20,20,88,88);
                orbit=g.Save();g.TranslateTransform(64,64);g.RotateTransform(-29);
                using(var pen=new Pen(Color.FromArgb(115,27,15,104),7f))g.DrawArc(pen,-59,-14,118,34,26,127);
                using(var gradient=new LinearGradientBrush(new PointF(-53,0),new PointF(55,0),C(135,236,255),C(252,213,255))){
                    using(var pen=new Pen(gradient,4.6f)){pen.StartCap=LineCap.Round;pen.EndCap=LineCap.Round;g.DrawArc(pen,-60,-17,120,34,-3,186);}
                }
                g.Restore(orbit);
                Glow(g,59,57,34,Color.FromArgb(175,151,255,255));
                Glint(g,58,56,lit?30:26,Color.White);
                Glint(g,81,42,8,Color.FromArgb(242,219,253,255));
                Glint(g,44,69,4,C(211,243,254));
                Glow(g,102,22,13,Color.FromArgb(150,250,167,90));
                Glint(g,102,22,10,C(255,232,168));
                using(var pin=new SolidBrush(Color.White)){g.FillEllipse(pin,84,78,3.5f,3.5f);g.FillEllipse(pin,28,33,3.5f,3.5f);}
            }
            return img;
        }
#if MAKE_ICON
        public static void Main(string[] args){
            int[] sizes={16,20,24,32,40,48,64,96,128,256};
            using(var file=new BinaryWriter(File.Create(args[0]))){
                file.Write((short)0);file.Write((short)1);file.Write((short)sizes.Length);
                int pos=6+16*sizes.Length;
                using(var payload=new MemoryStream()){
                    foreach(int size in sizes){
                        long before=payload.Position;
                        using(var b=Planet(size,false,true)){b.Save(payload,ImageFormat.Png);}
                        file.Write((byte)(size%256));file.Write((byte)(size%256));file.Write((short)0);
                        file.Write((short)1);file.Write((short)32);file.Write((int)(payload.Position-before));file.Write((int)(pos+before));
                    }
                    file.Write(payload.ToArray());
                }
            }
        }
#endif
    }
}
