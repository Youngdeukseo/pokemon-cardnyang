package com.pokemon.cardnyang;

import android.app.Activity;
import android.content.ContentValues;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Build;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebChromeClient;
import android.webkit.WebViewClient;
import android.os.Environment;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import androidx.webkit.JavaScriptReplyProxy;
import androidx.webkit.WebViewCompat;
import androidx.webkit.WebViewFeature;
import org.json.JSONObject;

import java.io.IOException;
import java.io.OutputStream;
import java.util.Arrays;
import java.util.Collections;

public class MainActivity extends Activity {
    private WebView webView;
    private static final String SITE_ORIGIN = "https://youngdeukseo.github.io";
    private static final String SITE_PATH = "/pokemon-cardnyang/";
    private static final String SITE_URL = SITE_ORIGIN + SITE_PATH + "?appVersion=1.0.4";
    private static final String PNG_PREFIX = "data:image/png;base64,";
    private static final byte[] PNG_SIGNATURE = {(byte) 137, 80, 78, 71, 13, 10, 26, 10};
    private static final int CREATE_PNG = 104;
    private LinearLayout root;
    private boolean savingImage;
    private byte[] pendingPng;
    private JavaScriptReplyProxy pendingReply;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(246, 247, 251));
        webView = new WebView(this);
        webView.setWebChromeClient(new WebChromeClient());
        if (WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) {
            WebViewCompat.addWebMessageListener(webView, "CardnyangImageSave",
                    Collections.singleton(SITE_ORIGIN), (view, message, origin, mainFrame, reply) -> {
                        if (!mainFrame || !isAppPage(view.getUrl())) return;
                        saveMarketImage(message.getData(), reply);
                    });
        }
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

    private boolean isAppPage(String url) {
        if (url == null) return false;
        Uri uri = Uri.parse(url);
        return "https".equals(uri.getScheme()) && "youngdeukseo.github.io".equals(uri.getHost())
                && (uri.getPort() == -1 || uri.getPort() == 443)
                && (SITE_PATH.equals(uri.getPath()) || (SITE_PATH + "index.html").equals(uri.getPath()));
    }

    private void saveMarketImage(String message, JavaScriptReplyProxy reply) {
        if (savingImage) {
            reply.postMessage("이미지를 저장하는 중입니다.");
            return;
        }
        if (message == null || message.length() > 24 * 1024 * 1024) {
            reply.postMessage("이미지 파일이 너무 큽니다.");
            return;
        }
        savingImage = true;
        new Thread(() -> {
            try {
                JSONObject request = new JSONObject(message);
                String filename = request.getString("filename").replaceAll("[\\p{Cntrl}/\\\\]", "_");
                if (filename.length() > 120 || !filename.endsWith(".png")) throw new IOException();
                String data = request.getString("png");
                if (!data.startsWith(PNG_PREFIX)) throw new IOException();
                byte[] png = Base64.decode(data.substring(PNG_PREFIX.length()), Base64.DEFAULT);
                if (!Arrays.equals(PNG_SIGNATURE, Arrays.copyOf(png, PNG_SIGNATURE.length))) throw new IOException();
                if (Build.VERSION.SDK_INT >= 29) {
                    saveToDownloads(filename, png);
                    finishSave(reply, "saved");
                } else {
                    runOnUiThread(() -> selectSaveLocation(filename, png, reply));
                }
            } catch (Exception error) {
                finishSave(reply, "이미지를 저장하지 못했습니다.");
            }
        }).start();
    }

    private void saveToDownloads(String filename, byte[] png) throws IOException {
        ContentValues values = new ContentValues();
        values.put(MediaStore.MediaColumns.DISPLAY_NAME, filename);
        values.put(MediaStore.MediaColumns.MIME_TYPE, "image/png");
        values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
        values.put(MediaStore.MediaColumns.IS_PENDING, 1);
        Uri file = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
        if (file == null) throw new IOException();
        try {
            writeImage(file, png);
            ContentValues published = new ContentValues();
            published.put(MediaStore.MediaColumns.IS_PENDING, 0);
            if (getContentResolver().update(file, published, null, null) != 1) throw new IOException();
        } catch (IOException | RuntimeException error) {
            getContentResolver().delete(file, null, null);
            throw error;
        }
    }

    private void writeImage(Uri file, byte[] png) throws IOException {
        try (OutputStream output = getContentResolver().openOutputStream(file)) {
            if (output == null) throw new IOException();
            output.write(png);
        }
    }

    private void selectSaveLocation(String filename, byte[] png, JavaScriptReplyProxy reply) {
        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE)
                .setType("image/png")
                .putExtra(Intent.EXTRA_TITLE, filename);
        try {
            pendingPng = png;
            pendingReply = reply;
            startActivityForResult(intent, CREATE_PNG);
        } catch (RuntimeException error) {
            pendingPng = null;
            pendingReply = null;
            finishSave(reply, "저장 위치를 열지 못했습니다.");
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != CREATE_PNG || pendingReply == null) return;
        byte[] png = pendingPng;
        JavaScriptReplyProxy reply = pendingReply;
        pendingPng = null;
        pendingReply = null;
        Uri uri = data == null ? null : data.getData();
        if (result != RESULT_OK || uri == null) {
            finishSave(reply, "이미지 저장을 취소했습니다.");
            return;
        }
        new Thread(() -> {
            try {
                writeImage(uri, png);
                finishSave(reply, "saved");
            } catch (IOException | RuntimeException error) {
                finishSave(reply, "이미지를 저장하지 못했습니다.");
            }
        }).start();
    }

    private void finishSave(JavaScriptReplyProxy reply, String message) {
        runOnUiThread(() -> {
            savingImage = false;
            reply.postMessage(message);
        });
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
