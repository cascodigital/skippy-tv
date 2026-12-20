package dev.skippy.channel;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;

// Destino de todo card: o Projectivy força o pacote do intent para o app dono do card,
// então o card abre aqui e daqui repassamos para o app real (extra "go" + "pkg").
public class Main extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent in = getIntent();
        String go = in.getStringExtra("go");
        if (go != null && go.startsWith("jf:")) {
            playJellyfin(this, go);
        } else if (go != null && !go.isEmpty()) {
            try {
                Intent v = new Intent(Intent.ACTION_VIEW, Uri.parse(go)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                String pkg = in.getStringExtra("pkg");
                if (pkg != null && !pkg.isEmpty()) v.setPackage(pkg);
                startActivity(v);
            } catch (Exception e) {
                Log.e(Sync.TAG, "abrir " + go, e);
                String pkg = in.getStringExtra("pkg");
                Intent l = pkg == null ? null : getPackageManager().getLeanbackLaunchIntentForPackage(pkg);
                if (l != null) startActivity(l.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            }
        } else {
            Sync.run(getApplicationContext());
        }
        finish();
    }

    static final String JF = "org.jellyfin.androidtv";

    // Card de filme/episódio (20/12/2026): "jf:<id>:<segundos>". Abre o app do Jellyfin e pede ao servidor que mande
    // ele tocar o item (o app só ouve o servidor em primeiro plano, medido); o servidor espera a sessão conectar.
    static void playJellyfin(android.content.Context c, String go) {
        String[] p = go.split(":");
        Intent l = c.getPackageManager().getLeanbackLaunchIntentForPackage(JF);
        if (l == null) l = c.getPackageManager().getLaunchIntentForPackage(JF);
        if (l == null) { Log.e(Sync.TAG, "Jellyfin não instalado"); return; }
        c.startActivity(l.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        if (p.length < 2 || !p[1].matches("[0-9a-f]{32}")) return;
        final String url = Config.SERVER + "/api/hub/play?id=" + p[1] + "&off=" + (p.length > 2 && p[2].matches("\\d+") ? p[2] : "0");
        new Thread(() -> {
            try {
                java.net.HttpURLConnection h = (java.net.HttpURLConnection) new java.net.URL(url).openConnection();
                h.setConnectTimeout(5000); h.setReadTimeout(20000);
                Log.i(Sync.TAG, "play " + url + " -> " + h.getResponseCode());
                h.disconnect();
            } catch (Exception e) { Log.e(Sync.TAG, "play " + url, e); }
        }).start();
    }
}
