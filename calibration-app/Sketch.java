package dev.skippy.calibration;

import android.content.Context;
import android.graphics.*;
import android.view.View;

/** Exaggerated drawing of a wrong (0, 2) or right (1) result. It is a hint, not a reference pattern. */
class Sketch extends View {
    private final String id;
    private final int state;
    private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
    private Canvas canvas;
    private float w,h;

    Sketch(Context context,String id,int state) {super(context);this.id=id;this.state=state;}

    private static int gray(int v) {return Color.rgb(v,v,v);}
    /** Coordinates are fractions of the drawing. */
    private void box(double x1,double y1,double x2,double y2,int color) {
        paint.setStyle(Paint.Style.FILL);paint.setColor(color);
        canvas.drawRect((float)x1*w,(float)y1*h,(float)x2*w,(float)y2*h,paint);
    }
    private void bars(int background,int... colors) {
        box(0,0,1,1,background);
        double step=.92/colors.length;
        for(int i=0;i<colors.length;i++) box(.04+step*(i+.15),.2,.04+step*(i+.85),.8,colors[i]);
    }
    private void bands(int... colors) {
        for(int i=0;i<colors.length;i++) box(i/(double)colors.length,0,(i+1)/(double)colors.length,1,colors[i]);
    }
    private int[] grays(int... values) {
        int[] out=new int[values.length];
        for(int i=0;i<out.length;i++) out[i]=gray(values[i]);
        return out;
    }
    @Override protected void onDraw(Canvas c) {
        canvas=c;w=getWidth();h=getHeight();
        boolean right=state==1;
        switch(id) {
            case "black":
                if(state==0) bars(gray(0),grays(0,0,0,0,0,0,0));
                else if(right) bars(gray(0),grays(0,0,0,20,38,58,80));
                else bars(gray(62),grays(48,62,74,86,100,118,138));
                break;
            case "white":
                bars(gray(245),right ? grays(185,200,214,226,236,245,245) : grays(245,245,245,245,245,245,245));break;
            case "highlights":
                bars(gray(130),right ? grays(130,160,188,212,232,240,240) : grays(130,250,250,250,250,250,250));break;
            case "sharpness":
                box(0,0,1,1,gray(128));
                for(int i=0;i<7;i++) {
                    double x=.1+.125*i, half=.008+.002*i;
                    if(!right) box(x-half-.014,.15,x+half+.014,.85,gray(240));
                    box(x-half,.15,x+half,.85,gray(28));
                }
                break;
            case "motion":
                box(0,0,1,1,gray(40));
                for(int i=0;i<4;i++) {
                    double x=.08+.24*i;
                    if(!right) for(int j=5;j>0;j--) box(x+.018*j,.15,x+.1+.018*j,.85,gray(40+(6-j)*18));
                    box(x,.15,x+.1,.85,gray(205));
                }
                break;
            case "filter":
                int[] lit={right?170:215,0,right?170:130,0,right?170:95,0,right?170:150,0};
                int[] blue=new int[8];
                for(int i=0;i<8;i++) blue[i]=Color.rgb(lit[i]/5,lit[i]/4,lit[i]);
                bands(blue);break;
            case "gray":
                int[] scale=new int[9];
                for(int i=0;i<9;i++) {int v=i*30;scale[i]=right ? gray(v) : Color.rgb(v*80/100,v*90/100,v);}
                bands(scale);break;
            case "gradient":
                int n=right ? 256 : 9;int[] ramp=new int[n];
                for(int i=0;i<n;i++) ramp[i]=gray(i*255/(n-1));
                if(right) {
                    paint.setStyle(Paint.Style.FILL);
                    paint.setShader(new LinearGradient(0,0,w,0,Color.BLACK,Color.WHITE,Shader.TileMode.CLAMP));
                    c.drawRect(0,0,w,h,paint);paint.setShader(null);
                } else bands(ramp);
                break;
            case "framing":
                box(0,0,1,1,Color.BLACK);
                paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(3);paint.setColor(gray(210));
                float unit=h/16;
                for(int i=right?0:2;i<4;i++) {
                    float gap=right ? 2+unit*i : unit*(i-2)-unit/2;
                    c.drawRect(gap,gap,w-gap,h-gap,paint);
                }
                float r=h*.27f, rx=right ? r : r*1.6f;
                c.drawOval(w/2-rx,h/2-r,w/2+rx,h/2+r,paint);
                break;
            case "uniformity":
                box(0,0,1,1,gray(118));
                if(!right) {
                    paint.setStyle(Paint.Style.FILL);
                    paint.setShader(new RadialGradient(w*.62f,h*.45f,h*.5f,gray(165),gray(118),Shader.TileMode.CLAMP));
                    c.drawRect(0,0,w,h,paint);paint.setShader(null);
                }
                break;
            default:
                boolean red=id.equals("red")||id.equals("yellow")||id.equals("magenta");
                boolean green=id.equals("green")||id.equals("yellow")||id.equals("cyan");
                boolean blu=id.equals("blue")||id.equals("cyan")||id.equals("magenta");
                int[] hue=new int[7];
                for(int i=0;i<7;i++) {
                    int v=right ? 75+30*i : Math.min(255,75+60*i);
                    hue[i]=Color.rgb(red?v:0,green?v:0,blu?v:0);
                }
                bands(hue);
        }
        paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(2);paint.setColor(0xff3d5557);
        c.drawRect(1,1,w-1,h-1,paint);
    }
}
