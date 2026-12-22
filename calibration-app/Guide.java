package dev.skippy.calibration;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.content.res.Configuration;
import android.graphics.Color;
import android.media.MediaPlayer;
import android.os.Bundle;
import android.os.Build;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.util.Scanner;

public class Guide extends Activity implements SurfaceHolder.Callback {
    private JSONArray tests;
    private JSONObject selected;
    private String mode = "SDR";
    private int lastIndex;
    private SurfaceView surface;
    private MediaPlayer player;
    private FrameLayout overlay;
    private boolean example;
    private final android.os.Handler timer = new android.os.Handler(android.os.Looper.getMainLooper());
    private final Runnable finish = () -> details(lastIndex);
    private final Runnable hide = () -> {if(overlay!=null) overlay.setVisibility(View.INVISIBLE);};
    private static final int INTRO = 0, MENU = 1, DETAILS = 2, VIDEO = 3;
    private int screen;
    private Context words;

    public void onCreate(Bundle saved) {
        super.onCreate(saved);
        chooseLanguage();
        getWindow().getDecorView().setSystemUiVisibility(5894);
        try (Scanner s = new Scanner(getAssets().open("index.json"), "UTF-8")) {
            tests = new JSONArray(s.useDelimiter("\\A").next());
        } catch (Exception e) { throw new IllegalStateException(e); }
        if (saved != null) {
            mode = saved.getString("mode","SDR");
            lastIndex = saved.getInt("index");
        }
        int restore=saved==null ? INTRO : saved.getInt("screen");
        if(restore==INTRO) introduction(); else if(restore==MENU) menu(); else details(lastIndex);
    }
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putInt("screen",screen);
        out.putString("mode",mode);
        out.putInt("index",lastIndex);
    }
    private int dp(int v) { return Math.round(getResources().getDisplayMetrics().density*v); }
    private static final int PAPER = 0xffeff4f0, MUTED = 0xffb2bfc1, MINT = 0xffa5ecd7;
    private android.graphics.drawable.GradientDrawable panel(int color, int border) {
        android.graphics.drawable.GradientDrawable bg = new android.graphics.drawable.GradientDrawable();
        bg.setColor(color); bg.setCornerRadius(dp(8)); bg.setStroke(dp(1),border);
        return bg;
    }
    private TextView label(String value, int size, int color) {
        TextView view = new TextView(this);
        view.setText(value); view.setTextSize(size); view.setTextColor(color);
        view.setIncludeFontPadding(false);
        return view;
    }
    private LinearLayout column() {
        LinearLayout view = new LinearLayout(this);
        view.setOrientation(LinearLayout.VERTICAL);
        return view;
    }
    private void space(LinearLayout view, int height) {
        view.addView(new Space(this),1,dp(height));
    }
    private Button button(String title) {
        Button b = new Button(this);
        b.setText(title); b.setAllCaps(false); b.setTextSize(17);
        b.setFocusable(true); b.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);
        b.setPadding(dp(14),0,dp(8),0); b.setTextColor(PAPER);
        b.setBackground(panel(0xff233338,0xff405457));
        b.setOnFocusChangeListener((v,focus) -> {
            b.setTextColor(focus ? 0xff10211d : PAPER);
            b.setBackground(panel(focus ? MINT : 0xff233338,focus ? Color.WHITE : 0xff405457));
        });
        return b;
    }
    private LinearLayout page() {
        LinearLayout root = new LinearLayout(this);
        root.setPadding(dp(38),dp(28),dp(38),dp(24));
        root.setBackground(new android.graphics.drawable.GradientDrawable(
            android.graphics.drawable.GradientDrawable.Orientation.TL_BR,
            new int[]{0xff192e31,0xff10191e,0xff121720}));
        setContentView(root);
        return root;
    }
    private String text(String key) {
        int id=getResources().getIdentifier(key,"string",getPackageName());
        return id==0 ? null : words.getString(id);
    }
    /** Central passes its own language as "lang" (pt or en). Without it, follow the system. */
    private void chooseLanguage() {
        String lang=getIntent().getStringExtra("lang");
        words=this;
        if("pt".equals(lang) || "en".equals(lang)) {
            Configuration config=new Configuration(getResources().getConfiguration());
            config.setLocale(new java.util.Locale(lang));
            words=createConfigurationContext(config);
        }
    }
    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        chooseLanguage();
        if(screen==INTRO) introduction(); else if(screen==MENU) menu(); else details(lastIndex);
    }
    /** Copy for one test: HDR wording first, the shared wording for single hues last. */
    private String text(JSONObject test,String field) {
        String id=test.optString("id"), value=null;
        if(test.optString("mode").equals("HDR10")) value=text(id+"_hdr_"+field);
        if(value==null) value=text(id+"_"+field);
        return value!=null ? value : text("hue_"+field);
    }
    private static LinearLayout.LayoutParams weight(float w) {return new LinearLayout.LayoutParams(0,-2,w);}
    private void introduction() {
        screen=INTRO;
        LinearLayout root=page();
        root.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout copy=column();
        root.addView(copy,weight(1.35f));
        copy.addView(label(text("intro_title"),36,PAPER)); space(copy,20);
        for(int i=1;i<=4;i++) {copy.addView(label(text("intro_"+i),18,PAPER)); space(copy,13);}
        space(copy,10);
        Button open=button(text("intro_go"));
        copy.addView(open,dp(238),dp(50));
        open.setOnClickListener(v -> menu()); open.requestFocus();
        root.addView(new Space(this),dp(40),1);
        LinearLayout card=column();
        card.setPadding(dp(22),dp(24),dp(22),dp(24));
        card.setBackground(panel(0xff122124,0xff3d5557));
        root.addView(card,weight(1));
        card.addView(label(text("intro_card"),22,MINT));
        for(int i=1;i<=3;i++) {space(card,14); card.addView(label(text("intro_card_"+i),17,PAPER));}
    }
    private void menu() {
        screen=MENU;
        leaveVideo();
        LinearLayout root=page();
        LinearLayout rail=column();
        root.addView(rail,dp(190),-1);
        rail.addView(label(text("app_name"),24,PAPER)); space(rail,24);
        rail.addView(label(text("format"),15,MUTED)); space(rail,8);
        for(String format : new String[]{"SDR","HDR10"}) {
            Button b=button(mode.equals(format) ? format+"   ✓" : format);
            rail.addView(b,-1,dp(45)); space(rail,6);
            b.setOnClickListener(v -> {
                mode=format;
                for(int i=0;i<tests.length();i++) {
                    if(mode.equals(tests.optJSONObject(i).optString("mode"))) {lastIndex=i;break;}
                }
                menu();
            });
        }
        space(rail,24);
        Button help=button(text("help"));
        rail.addView(help,-1,dp(45));help.setOnClickListener(v -> introduction());
        root.addView(new Space(this),dp(28),1);
        LinearLayout body=column();
        root.addView(body,new LinearLayout.LayoutParams(0,-1,1));
        ScrollView scroll=new ScrollView(this);
        body.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        TextView hint=label("",18,PAPER);
        hint.setPadding(dp(16),dp(12),dp(16),dp(12));
        hint.setBackground(panel(0xff122124,0xff3d5557));
        body.addView(hint,-1,-2);
        LinearLayout grid=column();scroll.addView(grid);
        grid.addView(label(text("tests_in").replace("{x}",mode),28,PAPER));
        Button focus=null;
        String previous=""; int col=0, number=0;
        LinearLayout row=null;
        for(int i=0;i<tests.length();i++) {
            JSONObject test=tests.optJSONObject(i);
            if(!mode.equals(test.optString("mode"))) continue;
            String group=test.optString("group");
            if(!group.equals(previous)) {
                space(grid,12);grid.addView(label(text("group_"+group),16,MINT));space(grid,4);
                previous=group;col=0;
            }
            if(col==0) {row=new LinearLayout(this);row.setWeightSum(4);grid.addView(row,-1,-2);}
            String name=text(test,"name");
            Button b=button(group.equals("basic") ? (++number)+". "+name : name);
            LinearLayout.LayoutParams cell=new LinearLayout.LayoutParams(0,dp(43),1);
            cell.setMargins(0,dp(2),dp(5),dp(2));row.addView(b,cell);
            final int index=i;
            final View.OnFocusChangeListener paint=b.getOnFocusChangeListener();
            b.setOnFocusChangeListener((v,on) -> {
                paint.onFocusChange(v,on);
                if(on) hint.setText(name+": "+text(test,"hint"));
            });
            b.setOnClickListener(v -> details(index));
            if(i==lastIndex) focus=b;
            col=(col+1)%4;
        }
        if(focus!=null) focus.requestFocus();
    }
    private void details(int index) {
        screen=DETAILS;
        leaveVideo();
        lastIndex=index;
        JSONObject test=tests.optJSONObject(index);
        LinearLayout root=page();
        LinearLayout copy=column();
        root.addView(copy,new LinearLayout.LayoutParams(0,-1,1.75f));
        copy.addView(label(text(test,"name")+"  ·  "+mode,30,PAPER));
        for(String part : new String[]{"see","do","ok"}) {
            space(copy,16);
            copy.addView(label(text("sec_"+part),16,MINT)); space(copy,5);
            copy.addView(label(text(test,part),19,PAPER));
        }
        copy.addView(new Space(this),new LinearLayout.LayoutParams(1,0,1));
        LinearLayout actions=new LinearLayout(this);
        copy.addView(actions);
        Button go=button(text("start")), demo=button(text("example"));
        actions.addView(go,dp(200),dp(48));
        actions.addView(new Space(this),dp(12),1);
        actions.addView(demo,dp(250),dp(48));
        go.setOnClickListener(v -> start(false));
        demo.setOnClickListener(v -> start(true));
        root.addView(new Space(this),dp(34),1);
        LinearLayout side=column();
        side.setGravity(Gravity.CENTER_VERTICAL);
        root.addView(side,new LinearLayout.LayoutParams(0,-1,1));
        String[] captions=text(test,"caps").split("\\|");
        int right=1;
        for(int i=0;i<captions.length;i++) {
            if(i>0) space(side,14);
            side.addView(new Sketch(this,test.optString("id"),i),-1,dp(captions.length==3 ? 108 : 150));
            space(side,6);
            side.addView(label((i==right ? "✓  " : "✕  ")+captions[i],16,i==right ? MINT : 0xffffb4a5));
        }
        go.requestFocus();
    }
    private void start(boolean demo) {
        screen=VIDEO;
        selected=tests.optJSONObject(lastIndex); example=demo;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        FrameLayout root=new FrameLayout(this);
        surface=new SurfaceView(this);
        surface.getHolder().addCallback(this);
        root.addView(surface,-1,-1);
        // Same layout as the pattern: nothing may cover the band between 30% and 75% of the height.
        overlay=new FrameLayout(this);
        String id=selected.optString("id");
        int ink=id.equals("white") || (id.equals("highlights") && !demo) ? 0xff202020
            : id.equals("uniformity") || id.equals("sharpness") ? Color.WHITE
            : id.startsWith("black") && !demo ? 0xff9a9a9a : 0xffd0d0d0;
        LinearLayout top=column();
        top.addView(label(text(selected,"name")+"  ·  "+mode,22,ink)); space(top,8);
        if(demo) {top.addView(label(text("example_tag"),17,ink)); space(top,5);}
        top.addView(label(text(selected,demo ? "demo" : "live"),18,ink));
        FrameLayout.LayoutParams at=new FrameLayout.LayoutParams(-1,-2,Gravity.TOP);
        at.setMargins(dp(52),dp(50),dp(52),0); overlay.addView(top,at);
        at=new FrameLayout.LayoutParams(-1,-2,Gravity.BOTTOM);
        at.setMargins(dp(52),0,dp(52),dp(52));
        overlay.addView(label(text(demo ? "keys_example" : "keys_test"),16,ink),at);
        root.addView(overlay,-1,-1);
        setContentView(root);
        root.setFocusable(true); root.requestFocus();
        if(id.equals("uniformity") && !demo) timer.postDelayed(hide,10000L);
    }
    private void leaveVideo() {
        releasePlayer(); surface=null; overlay=null;
        timer.removeCallbacks(hide);
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    private void following() {
        int next=lastIndex+1;
        if(next<tests.length() && mode.equals(tests.optJSONObject(next).optString("mode"))) details(next);
        else menu();
    }
    private void releasePlayer() {
        timer.removeCallbacks(finish);
        if(player!=null) {MediaPlayer old=player;player=null;old.release();}
    }
    public void surfaceCreated(SurfaceHolder holder) {
        if(surface!=null && holder==surface.getHolder()) play();
    }
    public void surfaceChanged(SurfaceHolder h,int format,int w,int height) {}
    public void surfaceDestroyed(SurfaceHolder h) {
        if(surface!=null && h==surface.getHolder()) releasePlayer();
    }
    private void play() {
        releasePlayer();
        final MediaPlayer current=new MediaPlayer(); player=current;
        try(AssetFileDescriptor fd=getAssets().openFd(selected.optString(example?"demo":"test"))) {
            current.setDataSource(fd.getFileDescriptor(),fd.getStartOffset(),fd.getLength());
            current.setDisplay(surface.getHolder());
            if(Build.VERSION.SDK_INT>=30 && selected.optString("id").equals("motion"))
                surface.getHolder().getSurface().setFrameRate(24000f/1001,Surface.FRAME_RATE_COMPATIBILITY_FIXED_SOURCE);
            current.setOnPreparedListener(p -> {
                if(player!=p) return;
                p.setLooping(true);
                p.start();
                timer.postDelayed(finish,300000L);
            });
            current.setOnErrorListener((p,w,e) -> {if(player==p) fail(w+"/"+e);return true;});
            current.prepareAsync();
        } catch(Exception e) {fail(e.toString());}
    }
    private void fail(String message) {
        android.util.Log.e("SkippyCalibration",message);
        details(lastIndex); Toast.makeText(this,text("error")+message,Toast.LENGTH_LONG).show();
    }
    @Override public void onBackPressed() {
        if(screen==VIDEO) details(lastIndex);
        else if(screen==DETAILS) menu();
        else super.onBackPressed();
    }
    @Override public boolean onKeyDown(int key,KeyEvent event) {
        boolean first=event.getRepeatCount()==0;
        if(key==KeyEvent.KEYCODE_ESCAPE) {if(first) onBackPressed();return true;}
        if(screen==VIDEO) {
            if(key==KeyEvent.KEYCODE_DPAD_CENTER || key==KeyEvent.KEYCODE_ENTER) {
                if(first && example) {leaveVideo();start(false);}
                else if(first) {
                    timer.removeCallbacks(hide);
                    overlay.setVisibility(overlay.getVisibility()==View.VISIBLE ? View.INVISIBLE : View.VISIBLE);
                }
                return true;
            }
            if(key==KeyEvent.KEYCODE_DPAD_RIGHT) {if(first && !example) following();return true;}
        }
        return super.onKeyDown(key,event);
    }
    @Override protected void onStop() {super.onStop(); if(screen==VIDEO) details(lastIndex);}
}
