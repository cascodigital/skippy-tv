package dev.skippy.channel;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.WebChromeClient;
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
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new Chrome());
        web.setInitialScale(100);
        root.addView(web, new FrameLayout.LayoutParams(1920, 1080));
        web.setPivotX(0); web.setPivotY(0);
        float k = getResources().getDisplayMetrics().widthPixels / 1920f;
        web.setScaleX(k); web.setScaleY(k);
        root.setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        setContentView(root);
        String path = getIntent().getStringExtra("path");
        web.loadUrl(Config.SERVER + (path != null && path.startsWith("/") ? path : "/tempo"));
        web.requestFocus();
    }

    static class Chrome extends WebChromeClient {
        @Override public boolean onConsoleMessage(ConsoleMessage m) {
            Log.i(TAG, m.messageLevel() + " " + m.message() + " @" + m.lineNumber());
            return true;
        }
    }

    @Override public void onBackPressed() { finish(); }

    @Override protected void onStop() { super.onStop(); finish(); }   // nada rodando em segundo plano

    @Override protected void onDestroy() {
        if (web != null) { web.loadUrl("about:blank"); web.destroy(); web = null; }
        super.onDestroy();
    }
}
