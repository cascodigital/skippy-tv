package dev.skippy.channel;

import android.app.Activity;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.view.View;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

// Central Skippy: filmes/séries (Jellyfin) + YouTube + Globo ao vivo numa tela (página /hub do skippy-cards).
// Desde 13/12/2026 é a TELA INICIAL do Shield (HomeAlias aponta pra cá); a home antiga (.Home) virou a CASA
// e os apps (inclusive o launcher original do Android TV) ficam na aba APPS.
// Não fecha nunca: quem volta do Jellyfin/YouTube pelo Home do controle cai no mesmo lugar da lista.
// Uso: intent:#Intent;component=dev.skippy.channel/.Hub;S.tab=yt;end   (tab: inicio|filmes|series|yt|globo)
public class Hub extends Activity {
    static final String TAG = "SkippyHub";
    final Handler ui = new Handler(Looper.getMainLooper());
    WebView web;
    String tab;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(5, 11, 20));
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(5, 11, 20));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);   // trailer mudo no destaque toca sozinho
        web.setWebViewClient(new Client(this));
        web.setWebChromeClient(new Chrome());
        web.addJavascriptInterface(new Bridge(this), "Skippy");
        web.setInitialScale(100);
        root.addView(web, new FrameLayout.LayoutParams(1920, 1080));
        web.setPivotX(0); web.setPivotY(0);
        float k = getResources().getDisplayMetrics().widthPixels / 1920f;
        web.setScaleX(k); web.setScaleY(k);
        root.setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        setContentView(root);
        if (!Home.FIRE) getPackageManager().setComponentEnabledSetting(new ComponentName(this, getPackageName() + ".HomeAlias"),
            PackageManager.COMPONENT_ENABLED_STATE_ENABLED, PackageManager.DONT_KILL_APP);
        load(getIntent());
        web.requestFocus();
    }

    void load(Intent i) {
        String t = i.getStringExtra("tab");
        tab = t != null && t.matches("[a-z]+") ? t : "inicio";
        web.loadUrl(Config.SERVER + "/hub?tab=" + tab);
    }

    // Home do controle: voltando de um app aberto pela Central = fica onde estava; já na Central = volta pro INÍCIO.
    // Com aba no intent (dock da CASA): troca a aba.
    @Override protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        String t = i.getStringExtra("tab");
        if (t != null) { web.evaluateJavascript("window.goTab && goTab('" + (t.matches("[a-z]+") ? t : "inicio") + "')", null); return; }
        // onNewIntent chega antes do onResume (que limpa a marca): marca ligada = voltando de um app
        if (i.hasCategory(Intent.CATEGORY_HOME) && !isAway(this)) web.evaluateJavascript("window.onHomePressed && onHomePressed()", null);
    }

    // a página é http (skippy-cards); banners do tema vêm do APK em /apk/...
    static class Client extends WebViewClient {   // estática: o d8 do build-tools 34 quebra com classe interna
        final Hub h;
        Client(Hub h) { this.h = h; }
        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            String p = r.getUrl().getPath();
            if (p != null && p.startsWith("/apk/") && !p.contains("..")) {
                try { return new WebResourceResponse(p.endsWith(".png") ? "image/png" : "application/octet-stream", null, h.getAssets().open(p.substring(5))); }
                catch (Exception e) { return null; }
            }
            return null;
        }
        // sem rede no boot (o Shield sobe antes do Wi-Fi) ou servidor fora: tela de espera e nova tentativa a cada 3 s, sem fim
        @Override public void onReceivedError(WebView v, WebResourceRequest r, android.webkit.WebResourceError e) {
            if (r.isForMainFrame()) retry(v, r.getUrl().toString(), String.valueOf(e.getDescription()));
        }
        @Override public void onReceivedHttpError(WebView v, WebResourceRequest r, WebResourceResponse resp) {
            if (r.isForMainFrame() && resp.getStatusCode() >= 500) retry(v, r.getUrl().toString(), "HTTP " + resp.getStatusCode());
        }
        void retry(WebView v, String url, String why) {
            Log.w(TAG, "sem servidor (" + why + "), nova tentativa em 3 s: " + url);
            v.loadDataWithBaseURL(null, OFF, "text/html", "utf-8", null);
            v.postDelayed(() -> { if (v.getUrl() == null || !v.getUrl().startsWith("http")) v.loadUrl(url); }, 3000);
        }
    }
    static final String OFF = "<html><body style=\"margin:0;background:#040912;color:#5ce1ff;font:600 28px sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;letter-spacing:6px\">CONECTANDO AO SKIPPY…</body></html>";

    static class Chrome extends WebChromeClient {
        @Override public boolean onConsoleMessage(ConsoleMessage m) {
            Log.i(TAG, m.messageLevel() + " " + m.message() + " @" + m.lineNumber());
            return true;
        }
    }

    static class Bridge {
        final Hub h;
        Bridge(Hub h) { this.h = h; }
        // abre um link (youtube.com/watch, globoplay) direto no app dono
        @JavascriptInterface public void view(String url, String pkg) { h.ui.post(() -> h.view(url, pkg)); }
        @JavascriptInterface public void launch(String spec) { h.ui.post(() -> h.launch(spec)); }
        // abre passando o idioma escolhido na Central (app Ajustar imagem)
        @JavascriptInterface public void launchLang(String spec, String lang) { h.ui.post(() -> h.launch(spec, lang)); }
        // versão instalada de um app (vigia: sem o app do Jellyfin não há play)
        @JavascriptInterface public String ver(String pkg) {
            try { return h.getPackageManager().getPackageInfo(pkg, 0).versionName; } catch (Exception e) { return ""; }
        }
        @JavascriptInterface public void exit() { }
        // música tocando nesta TV: segura o protetor de tela (ele tiraria a Central da frente e a música pausaria)
        @JavascriptInterface public void keepOn(boolean on) {
            h.ui.post(() -> { int f = android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON; if (on) h.getWindow().addFlags(f); else h.getWindow().clearFlags(f); });
        }
        @JavascriptInterface public String apps() { return Home.listApps(h); }
        // protetor de tela: minutos até o Dream entrar (0 = desligado). Precisa de WRITE_SETTINGS (appops) e WRITE_SECURE_SETTINGS (pm grant)
        @JavascriptInterface public int saverGet() {
            try {
                if (android.provider.Settings.Secure.getInt(h.getContentResolver(), "screensaver_enabled", 1) == 0) return 0;
                return Math.max(1, android.provider.Settings.System.getInt(h.getContentResolver(), android.provider.Settings.System.SCREEN_OFF_TIMEOUT, 900000) / 60000);
            } catch (Exception e) { return -1; }
        }
        @JavascriptInterface public boolean saverSet(int min) {
            try {
                android.content.ContentResolver r = h.getContentResolver();
                android.provider.Settings.Secure.putInt(r, "screensaver_enabled", min > 0 ? 1 : 0);
                if (min > 0) {
                    android.provider.Settings.Secure.putString(r, "screensaver_components", "dev.skippy.channel/.Dream");
                    android.provider.Settings.System.putInt(r, android.provider.Settings.System.SCREEN_OFF_TIMEOUT, min * 60000);
                }
                return true;
            } catch (Exception e) { Log.w("SkippyHub", "saver", e); return false; }
        }
        @JavascriptInterface public boolean has(String spec) {
            try {
                String[] p = spec.split("/", 2);
                h.getPackageManager().getActivityInfo(new ComponentName(p[0], p[1].startsWith(".") ? p[0] + p[1] : p[1]), 0);
                return true;
            } catch (Exception e) { return false; }
        }
        // a home antiga (cards, câmera, energia, tempo), agora a CASA
        // tela CASA (13/12/2026): página /casa do skippy-cards numa Page que fica viva enquanto se abre câmera/tempo/energia
        @JavascriptInterface public void casa() { h.ui.post(() -> h.startActivity(new Intent(h, Page.class).putExtra("path", "/casa").putExtra("keep", true))); }
        @JavascriptInterface public void ponte() { h.ui.post(() -> h.startActivity(new Intent(h, Ponte.class))); }
    }

    void view(String url, String pkg) {
        try {
            Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
            if (pkg != null && !pkg.isEmpty()) i.setPackage(pkg);
            startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            // O Voltar do Jellyfin/YouTube fica preso dentro deles (vai pra home do app). Marca a saída: o próximo
            // Home do controle (a home é a nossa) traz a Central de volta em vez da tela inicial. Ver Home.onNewIntent.
            away(this, true);
        } catch (Exception e) { Log.e(TAG, "view " + url, e); launch(pkg); }
    }

    // pacote ou pacote/activity
    void launch(String spec) { launch(spec, null); }
    void launch(String spec, String lang) {
        try {
            Intent i;
            if (spec.contains("/")) {
                String[] p = spec.split("/", 2);
                i = new Intent(Intent.ACTION_MAIN).setComponent(new ComponentName(p[0], p[1].startsWith(".") ? p[0] + p[1] : p[1]));
            } else {
                i = getPackageManager().getLeanbackLaunchIntentForPackage(spec);
                if (i == null) i = getPackageManager().getLaunchIntentForPackage(spec);
            }
            if (i != null && lang != null) i.putExtra("lang", lang);
            if (i != null) { startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); away(this, true); }
        } catch (Exception e) { Log.e(TAG, "launch " + spec, e); }
    }

    static final String PREFS = "hub";
    static void away(android.content.Context c, boolean on) {
        c.getSharedPreferences(PREFS, MODE_PRIVATE).edit().putLong("away", on ? System.currentTimeMillis() : 0).apply();
    }
    // saiu da Central pra assistir algo há menos de 6 h e ainda não voltou
    static boolean isAway(android.content.Context c) {
        long t = c.getSharedPreferences(PREFS, MODE_PRIVATE).getLong("away", 0);
        return t > 0 && System.currentTimeMillis() - t < 6 * 3600 * 1000L;
    }

    @Override protected void onPause() { super.onPause(); if (web != null) web.evaluateJavascript("window.onAway && onAway()", null); }

    @Override protected void onResume() {
        super.onResume();
        away(this, false);
        if (web != null) web.evaluateJavascript("window.onShow && onShow()", null);
    }

    // Voltar: a página decide (série -> lista -> barra de cima). É a tela inicial: nunca fecha.
    // botão ≡: no Shield o sistema engole o KEYCODE_MENU antes do app (medido 13/12/2026); fica pra outros aparelhos. No Shield o menu é segurar OK.
    @Override public boolean dispatchKeyEvent(android.view.KeyEvent e) {
        if (e.getKeyCode() == android.view.KeyEvent.KEYCODE_MENU) {
            if (e.getAction() == android.view.KeyEvent.ACTION_UP) web.evaluateJavascript("window.onMenu && onMenu()", null);
            return true;
        }
        return super.dispatchKeyEvent(e);
    }

    @Override public void onBackPressed() {
        web.evaluateJavascript("window.onBack ? onBack() : false", v -> { });
    }

    @Override protected void onDestroy() {
        if (web != null) { web.loadUrl("about:blank"); web.destroy(); web = null; }
        super.onDestroy();
    }
}
