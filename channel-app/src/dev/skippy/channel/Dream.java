package dev.skippy.channel;

import android.graphics.Color;
import android.service.dreams.DreamService;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

// Protetor de tela do Shield: artes da biblioteca (Jellyfin) passando (página /dream do skippy-cards).
// Ligar: settings put secure screensaver_components dev.skippy.channel/.Dream ; screensaver_enabled 1
public class Dream extends DreamService {
    WebView web;

    @Override public void onAttachedToWindow() {
        super.onAttachedToWindow();
        setInteractive(false);   // qualquer tecla acorda
        setFullscreen(true);
        setScreenBright(true);
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        web.setWebViewClient(new WebViewClient());
        web.setInitialScale(100);
        root.addView(web, new FrameLayout.LayoutParams(1920, 1080));
        web.setPivotX(0); web.setPivotY(0);
        float k = getResources().getDisplayMetrics().widthPixels / 1920f;
        web.setScaleX(k); web.setScaleY(k);
        setContentView(root);
    }

    @Override public void onDreamingStarted() {
        super.onDreamingStarted();
        if (web != null) web.loadUrl(Config.SERVER + "/dream");
    }

    @Override public void onDreamingStopped() {
        if (web != null) web.loadUrl("about:blank");
        super.onDreamingStopped();
    }

    @Override public void onDetachedFromWindow() {
        if (web != null) { web.destroy(); web = null; }
        super.onDetachedFromWindow();
    }
}
