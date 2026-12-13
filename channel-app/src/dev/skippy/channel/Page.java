package dev.skippy.channel;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.content.Intent;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

// Tela cheia simples (sem câmera): páginas do skippy-cards abertas pelos cards da home, ex.: /tempo e /energia.
// Uso: intent:#Intent;component=dev.skippy.channel/.Page;S.path=/tempo;end
// Página desenhada em 1920x1080 e esticada pra tela (mesmo truque da Ponte com url: WebView em 4K pesa).
public class Page extends Activity {
    static final String TAG = "SkippyPage";
    WebView web;
    boolean keep;   // /casa: continua viva por baixo de câmera/tempo/energia (Voltar nelas devolve pra Casa)

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.rgb(5, 11, 20));
        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(5, 11, 20));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        web.setInitialScale(100);
        root.addView(web, new FrameLayout.LayoutParams(1920, 1080));
        web.setPivotX(0); web.setPivotY(0);
        float k = getResources().getDisplayMetrics().widthPixels / 1920f;
        web.setScaleX(k); web.setScaleY(k);
        root.setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        setContentView(root);
        keep = getIntent().getBooleanExtra("keep", false);
        web.addJavascriptInterface(new Bridge(this), "Casa");
        String path = getIntent().getStringExtra("path");
        web.loadUrl(Config.SERVER + (path != null && path.startsWith("/") ? path : "/tempo"));
        web.requestFocus();
    }

    static final String OFF = "<html><body style=\"margin:0;background:#040912;color:#5ce1ff;font:600 28px sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;letter-spacing:6px\">CONECTANDO AO SKIPPY…</body></html>";
    static class Client extends WebViewClient {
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

    static class Chrome extends WebChromeClient {
        @Override public boolean onConsoleMessage(ConsoleMessage m) {
            Log.i(TAG, m.messageLevel() + " " + m.message() + " @" + m.lineNumber());
            return true;
        }
    }

    @Override public void onBackPressed() { finish(); }

    @Override protected void onStop() { super.onStop(); if (!keep) finish(); }   // nada rodando em segundo plano (a Casa pausa o JS escondida)
    @Override protected void onPause() { super.onPause(); if (web != null) web.onPause(); }
    @Override protected void onResume() { super.onResume(); if (web != null) web.onResume(); }

    // ponte pra página: abrir outra tela do Skippy (intent:#Intent;component=dev.skippy.channel/...) e voltar
    static class Bridge {
        final Page p;
        Bridge(Page p) { this.p = p; }
        @JavascriptInterface public void open(String uri) {
            p.runOnUiThread(() -> {
                try {
                    Intent i = Intent.parseUri(uri, Intent.URI_INTENT_SCHEME);
                    if (i.getComponent() == null || !p.getPackageName().equals(i.getComponent().getPackageName())) return;   // só telas do próprio app
                    p.startActivity(i);
                } catch (Exception e) { Log.w(TAG, "open " + uri, e); }
            });
        }
        @JavascriptInterface public void back() { p.runOnUiThread(p::finish); }
    }

    @Override protected void onDestroy() {
        if (web != null) { web.loadUrl("about:blank"); web.destroy(); web = null; }
        super.onDestroy();
    }
}
