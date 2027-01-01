package com.pokemon.cardnyang;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebChromeClient;
import android.webkit.WebViewClient;
import android.webkit.DownloadListener;
import android.app.DownloadManager;
import android.os.Environment;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {
    private WebView webView;
    private static final String SITE_URL = "https://youngdeukseo.github.io/pokemon-cardnyang/?appVersion=20261230-888ad28";
    private LinearLayout root;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(246, 247, 251));
        webView = new WebView(this);
        webView.setWebChromeClient(new WebChromeClient());
        webView.setDownloadListener((url, userAgent, contentDisposition, mimeType, contentLength) -> {
            DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
            request.setTitle("장터용 카드 이미지");
            request.setDescription("장터용 카드 목록 이미지를 저장하는 중입니다.");
            request.setMimeType(mimeType != null ? mimeType : "image/png");
            request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "판매묶음_장터용.png");
            ((DownloadManager) getSystemService(DOWNLOAD_SERVICE)).enqueue(request);
        });
        webView.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView view, String url) { webView.setVisibility(View.VISIBLE); }
            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) showError();
            }
        });
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setLoadWithOverviewMode(false);
        settings.setUseWideViewPort(false);
        root.addView(webView, new LinearLayout.LayoutParams(-1, -1));
        setContentView(root);
        webView.clearCache(true);
        webView.loadUrl(SITE_URL);
    }

    private void showError() {
        webView.setVisibility(View.GONE);
        LinearLayout error = new LinearLayout(this);
        error.setOrientation(LinearLayout.VERTICAL);
        error.setGravity(Gravity.CENTER);
        error.setPadding(40, 40, 40, 40);
        TextView title = new TextView(this);
        title.setText("카드 관리 앱을 불러오지 못했습니다");
        title.setTextSize(20);
        title.setTextColor(Color.rgb(24, 50, 74));
        title.setGravity(Gravity.CENTER);
        error.addView(title);
        TextView message = new TextView(this);
        message.setText("인터넷 연결을 확인한 뒤 다시 시도해 주세요.");
        message.setTextSize(14);
        message.setGravity(Gravity.CENTER);
        error.addView(message);
        Button retry = new Button(this);
        retry.setText("다시 시도");
        retry.setOnClickListener(v -> { root.removeView(error); webView.setVisibility(View.VISIBLE); webView.reload(); });
        error.addView(retry);
        Button browser = new Button(this);
        browser.setText("브라우저에서 열기");
        browser.setOnClickListener(v -> startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(SITE_URL))));
        error.addView(browser);
        root.addView(error, new LinearLayout.LayoutParams(-1, -1));
    }

    @Override public void onBackPressed() {
        if (webView.canGoBack()) webView.goBack(); else super.onBackPressed();
    }
}
