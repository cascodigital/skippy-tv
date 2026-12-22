package dev.skippy.calibration;

import android.app.Activity;
import android.content.res.AssetFileDescriptor;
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
    private boolean example;
    private final android.os.Handler timer = new android.os.Handler(android.os.Looper.getMainLooper());
    private final Runnable advance = this::next;
    private Button lastButton;

    public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().getDecorView().setSystemUiVisibility(5894);
        try (Scanner s = new Scanner(getAssets().open("index.json"), "UTF-8")) {
            tests = new JSONArray(s.useDelimiter("\\A").next());
        } catch (Exception e) { throw new IllegalStateException(e); }
        if (saved != null) {
            mode = saved.getString("mode","SDR");
            lastIndex = saved.getInt("index");
        }
        if(saved==null || saved.getBoolean("intro")) introduction(); else menu();
    }
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putBoolean("intro",inIntro);
        out.putString("mode",mode);
        out.putInt("index",lastIndex);
    }
    private int dp(int v) { return Math.round(getResources().getDisplayMetrics().density*v); }
    private static final int PAPER = 0xffeff4f0, MUTED = 0xffb2bfc1, MINT = 0xffa5ecd7;
    private boolean inIntro;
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
    private void introduction() {
        inIntro=true;
        LinearLayout root=page();
        root.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout copy=column();
        root.addView(copy,new LinearLayout.LayoutParams(0,-2,1.2f));
        copy.addView(label("Ajustar a imagem",38,PAPER));
        space(copy,16);
        copy.addView(label("Use a luz em que costuma ver filmes. Comece em SDR e repita em HDR10 com a TV indicando HDR.",20,MUTED));
        space(copy,22);
        copy.addView(label("Primeiro, observe o exemplo. Depois, abra o menu de imagem com o controle da TV e ajuste o padrão real.",18,PAPER));
        space(copy,24);
        Button open=button("Escolher um teste   →");
        copy.addView(open,dp(238),dp(50));
        open.setOnClickListener(v -> menu()); open.requestFocus();
        root.addView(new Space(this),dp(40),1);
        LinearLayout card=column();
        card.setPadding(dp(22),dp(24),dp(22),dp(24));
        card.setBackground(panel(0xff122124,0xff3d5557));
        root.addView(card,new LinearLayout.LayoutParams(0,-2,1));
        card.addView(label("O que procurar",23,PAPER)); space(card,16);
        LinearLayout steps=new LinearLayout(this);
        for(int level : new int[]{12,24,38,55,77,105,140,185}) {
            View patch=new View(this);
            patch.setBackgroundColor(Color.rgb(level,level,level));
            steps.addView(patch,new LinearLayout.LayoutParams(0,dp(68),1));
        }
        card.addView(steps); space(card,12);
        card.addView(label("Neste exemplo, cada faixa sai um pouco do preto.",16,MUTED));
        space(card,20);
        card.addView(label("OK pula o exemplo. Voltar ou Esc retorna à lista durante o teste.",16,PAPER));
    }
    private void menu() {
        inIntro=false;
        releasePlayer(); surface=null;
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout root=page();
        LinearLayout rail=column();
        root.addView(rail,dp(190),-1);
        rail.addView(label("Ajustar imagem",24,PAPER)); space(rail,24);
        rail.addView(label("Formato do sinal",15,MUTED)); space(rail,8);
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
        Button help=button("Instruções");
        rail.addView(help,-1,dp(45));help.setOnClickListener(v -> introduction());
        root.addView(new Space(this),dp(28),1);
        ScrollView scroll=new ScrollView(this);
        root.addView(scroll,new LinearLayout.LayoutParams(0,-1,1));
        LinearLayout grid=column();scroll.addView(grid);
        grid.addView(label("Testes em "+mode,28,PAPER));space(grid,4);
        grid.addView(label("12 s de exemplo   ·   5 min para ajustar",16,MUTED));
        lastButton=null;
        String previous=""; int col=0;
        LinearLayout row=null;
        for(int i=0;i<tests.length();i++) {
            JSONObject test=tests.optJSONObject(i);
            if(!mode.equals(test.optString("mode"))) continue;
            String name=test.optString("name");
            String group=test.optString("group");
            if(group.equals("Avançado")) group =
                java.util.Arrays.asList("Vermelho","Verde","Azul","Ciano","Magenta","Amarelo","Filtro RGB").contains(name)
                ? "Cores e canais" : "Cinzas e painel";
            if(!group.equals(previous)) {
                space(grid,12);grid.addView(label(group,16,MINT));space(grid,4);
                previous=group;col=0;
            }
            if(col==0) {row=new LinearLayout(this);grid.addView(row);}
            Button b=button(name);
            LinearLayout.LayoutParams cell=new LinearLayout.LayoutParams(0,dp(43),1);
            cell.setMargins(0,dp(2),dp(5),dp(2));row.setWeightSum(4);row.addView(b,cell);
            final int index=i;
            b.setOnClickListener(v -> {lastIndex=index;start(test);});
            if(i==lastIndex) lastButton=b;
            col=(col+1)%4;
        }
        if(lastButton!=null) lastButton.requestFocus();
    }
    private void start(JSONObject test) {
        selected=test; example=true;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        surface=new SurfaceView(this);
        surface.getHolder().addCallback(this);setContentView(surface);
    }
    private void releasePlayer() {
        timer.removeCallbacks(advance);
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
            if(Build.VERSION.SDK_INT>=30 && selected.optString("name").equals("Movimento"))
                surface.getHolder().getSurface().setFrameRate(24000f/1001,Surface.FRAME_RATE_COMPATIBILITY_FIXED_SOURCE);
            current.setOnPreparedListener(p -> {
                if(player!=p) return;
                p.start();
                timer.postDelayed(advance,example ? 12000L : 300000L);
            });
            current.setOnInfoListener((p,what,extra) -> {
                if(player==p && what==MediaPlayer.MEDIA_INFO_VIDEO_RENDERING_START) {
                    timer.removeCallbacks(advance);
                    timer.postDelayed(advance,example ? 12000L : 300000L);
                }
                return false;
            });
            current.setOnErrorListener((p,w,e) -> {if(player==p) fail(w+"/"+e);return true;});
            current.prepareAsync();
        } catch(Exception e) {fail(e.toString());}
    }
    private void fail(String message) {
        android.util.Log.e("SkippyCalibration",message);
        menu(); Toast.makeText(this,"Falha ao reproduzir: "+message,Toast.LENGTH_LONG).show();
    }
    private void next() {
        if(example) {example=false;play();} else menu();
    }
    @Override public void onBackPressed() {if(surface!=null) menu(); else super.onBackPressed();}
    @Override public boolean onKeyDown(int key,KeyEvent event) {
        if(key==KeyEvent.KEYCODE_ESCAPE) {if(event.getRepeatCount()==0) onBackPressed();return true;}
        if(surface!=null && (key==KeyEvent.KEYCODE_DPAD_CENTER || key==KeyEvent.KEYCODE_ENTER)) {
            if(example && event.getRepeatCount()==0) next();
            return true;
        }
        return super.onKeyDown(key,event);
    }
    @Override protected void onStop() {super.onStop(); if(surface!=null) menu();}
}
