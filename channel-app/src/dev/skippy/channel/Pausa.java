package dev.skippy.channel;

import android.graphics.Color;
import android.graphics.PixelFormat;
import android.app.usage.UsageEvents;
import android.app.usage.UsageStatsManager;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.Display;
import android.view.Gravity;
import android.view.WindowManager;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.widget.FrameLayout;


// Painel geek da pausa (20/12/2026, v2): enquanto o player do Jellyfin está PAUSADO, desenha /pausa do skippy-cards por cima.
// v2: qualquer botão do controle tira o painel da frente na hora (ele tapava o menu de áudio/legenda do Jellyfin) e ele
// volta 5 s depois do último botão, se ainda pausado. Por isso é serviço de ACESSIBILIDADE: vê as teclas sem consumir
// (onKeyEvent devolve false, o Jellyfin recebe tudo) e desenha com TYPE_ACCESSIBILITY_OVERLAY (sem foco nem toque).
// Sinal de pausa: o app do Jellyfin NÃO publica play/pausa na MediaSession (fica em state=0, medido), mas avisa o
// servidor em ~2 s. Com o Jellyfin na frente (estatísticas de uso), pergunta /api/hub/pausa?leve=1 a cada 1,5 s.
//   adb shell settings put secure enabled_accessibility_services dev.skippy.channel/dev.skippy.channel.Pausa
//   adb shell settings put secure accessibility_enabled 1
//   adb shell appops set dev.skippy.channel GET_USAGE_STATS allow
public class Pausa extends android.accessibilityservice.AccessibilityService {
    static final String TAG = "SkippyPausa";
    static final String JF = "org.jellyfin.androidtv";
    static final long QUIETO = 5000;   // ms sem botão antes de (re)aparecer: o Jellyfin esconde os controles dele em ~5 s
    final Handler ui = new Handler(Looper.getMainLooper());
    final java.util.concurrent.ExecutorService net = java.util.concurrent.Executors.newSingleThreadExecutor();
    UsageStatsManager usm;
    String fg = "";
    long seen, lastKey;
    volatile boolean alive, busy;
    boolean paused;
    FrameLayout root;
    WebView web;
    boolean shown;

    @Override protected void onServiceConnected() {
        usm = (UsageStatsManager) getSystemService(USAGE_STATS_SERVICE);
        seen = System.currentTimeMillis() - 24L * 3600000;   // app que já estava na frente antes do serviço ligar (reinstalação)
        alive = true;
        ui.post(this::loop);
        Log.i(TAG, "ligado");
    }

    @Override public void onAccessibilityEvent(android.view.accessibility.AccessibilityEvent e) {}   // app da frente vem das estatísticas de uso (provado)

    @Override public void onInterrupt() {}

    // só observa: false = a tecla segue pro Jellyfin. Botão = alguém está mexendo no player, sai da frente.
    @Override protected boolean onKeyEvent(android.view.KeyEvent k) {
        if (k.getAction() == android.view.KeyEvent.ACTION_DOWN) { Log.i(TAG, "tecla " + k.getKeyCode() + (shown ? " (escondendo)" : "")); lastKey = android.os.SystemClock.elapsedRealtime(); if (shown) ui.post(this::hide); }
        return false;
    }

    @Override public boolean onUnbind(android.content.Intent i) { alive = false; ui.removeCallbacksAndMessages(null); hide(); return false; }

    void loop() {
        if (!alive) return;
        foreground();
        if (JF.equals(fg)) ask(); else { paused = false; hide(); }
        if (paused && !shown && android.os.SystemClock.elapsedRealtime() - lastKey >= QUIETO) show();
        ui.postDelayed(this::loop, 1500);
    }

    // último app que veio pra frente (eventos desde a última olhada)
    void foreground() {
        try {
            long now = System.currentTimeMillis();
            UsageEvents ev = usm.queryEvents(seen, now);
            UsageEvents.Event e = new UsageEvents.Event();
            while (ev.hasNextEvent()) {
                ev.getNextEvent(e);
                if (e.getEventType() == UsageEvents.Event.MOVE_TO_FOREGROUND && e.getTimeStamp() >= seen) { fg = e.getPackageName(); seen = e.getTimeStamp(); }
            }
        } catch (Exception ex) { Log.w(TAG, "fg", ex); }
    }

    void ask() {
        if (busy) return;
        busy = true;
        net.execute(() -> {
            boolean p = false;
            try {
                java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL(Config.SERVER + "/api/hub/pausa?leve=1").openConnection();
                c.setConnectTimeout(1500); c.setReadTimeout(2500);
                try (java.io.InputStream in = c.getInputStream()) {
                    p = new String(readAll(in), "UTF-8").contains("\"p\": true");
                }
            } catch (Exception ex) { /* servidor fora: não mexe no painel */ busy = false; return; }
            final boolean paused = p;
            ui.post(() -> {
                busy = false;
                this.paused = paused && JF.equals(fg);
                if (!this.paused) hide();
                else if (android.os.SystemClock.elapsedRealtime() - lastKey >= QUIETO) show();
            });
        });
    }

    static byte[] readAll(java.io.InputStream in) throws java.io.IOException {
        java.io.ByteArrayOutputStream o = new java.io.ByteArrayOutputStream(); byte[] b = new byte[1024]; int n;
        while ((n = in.read(b)) > 0) o.write(b, 0, n);
        return o.toByteArray();
    }

    void show() {
        if (shown) return;
        try {
            WindowManager wm = (WindowManager) getSystemService(WINDOW_SERVICE);
            if (root == null) {
                root = new FrameLayout(this);
                web = new WebView(this);
                web.setBackgroundColor(Color.TRANSPARENT);
                WebSettings s = web.getSettings();
                s.setJavaScriptEnabled(true);
                s.setDomStorageEnabled(true);
                web.setInitialScale(100);
                root.addView(web, new FrameLayout.LayoutParams(1920, 1080));
                web.setPivotX(0); web.setPivotY(0);
                float k = getResources().getDisplayMetrics().widthPixels / 1920f;
                web.setScaleX(k); web.setScaleY(k);
            }
            WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
                    | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                PixelFormat.TRANSLUCENT);
            lp.gravity = Gravity.TOP | Gravity.START;
            wm.addView(root, lp);
            shown = true;
            web.loadUrl(Config.SERVER + "/pausa?disp=" + display());   // recarrega a cada pausa: dados frescos, sem timer rodando no play
            Log.i(TAG, "pausado: painel na tela");
        } catch (Exception e) { Log.e(TAG, "show", e); }
    }

    void hide() {
        if (!shown) return;
        shown = false;
        try {
            web.loadUrl("about:blank");
            ((WindowManager) getSystemService(WINDOW_SERVICE)).removeView(root);
        } catch (Exception e) { Log.e(TAG, "hide", e); }
    }

    // modo de vídeo que a TV está recebendo agora (casamento de taxa de quadros do Shield aparece aqui)
    String display() {
        try {
            Display d = ((WindowManager) getSystemService(WINDOW_SERVICE)).getDefaultDisplay();
            Display.Mode m = d.getMode();
            StringBuilder b = new StringBuilder(m.getPhysicalWidth() + "x" + m.getPhysicalHeight() + "@" + String.format(java.util.Locale.US, "%.3f", m.getRefreshRate()));
            Display.HdrCapabilities h = d.getHdrCapabilities();
            if (h != null) for (int t : h.getSupportedHdrTypes())
                b.append(t == Display.HdrCapabilities.HDR_TYPE_DOLBY_VISION ? ",DV" : t == Display.HdrCapabilities.HDR_TYPE_HDR10 ? ",HDR10"
                    : t == Display.HdrCapabilities.HDR_TYPE_HLG ? ",HLG" : t == 4 ? ",HDR10+" : "");
            return java.net.URLEncoder.encode(b.toString(), "UTF-8");
        } catch (Exception e) { return ""; }
    }
}
