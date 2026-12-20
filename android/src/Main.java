package io.github.yufengnigel.shizidesk;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.ImageDecoder;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class Main extends Activity {
    static final String BASE = "https://appassets.androidplatform.net/shizidesk/";
    static final int PHOTO=1, PICK=2, SAVE=3;
    static final int GRANT = Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION;
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private WebView view;
    private Uri shot;
    private String exportText;
    private boolean initialized;

    private final class Assets extends WebViewClient {
        private String ticket;
        private byte[] photo;

        synchronized void offer(byte[] data) {
            photo=data;
            ticket=UUID.randomUUID().toString();
            view.evaluateJavascript("window.shiziImage('" + ticket + "')", null);
        }
        private synchronized InputStream consume(String path) throws IOException {
            if (photo == null || !path.equals("incoming/" + ticket)) throw new IOException();
            InputStream in = new ByteArrayInputStream(photo);
            photo = null;
            return in;
        }
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            return true;
        }
        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            String url = r.getUrl().toString();
            if (url.startsWith(BASE) && "GET".equals(r.getMethod())) {
                String name = url.substring(BASE.length());
                try {
                    if (name.startsWith("incoming/")) {
                        return new WebResourceResponse("image/jpeg", null, 200, "OK",
                            Collections.singletonMap("Cache-Control","no-store"), consume(name));
                    }
                    if (!name.matches("(assets/|engine/)?[A-Za-z0-9._-]+") || name.contains("..")) throw new IOException();
                    String mime = "application/octet-stream";
                    if (name.endsWith(".html")) mime = "text/html";
                    if (name.endsWith(".txt")) mime = "text/plain";
                    if (name.endsWith(".js") || name.endsWith(".mjs")) mime = "text/javascript";
                    if (name.endsWith(".wasm")) mime = "application/wasm";
                    if (name.endsWith(".css")) mime = "text/css";
                    if (name.endsWith(".json")) mime = "application/json";
                    if (name.endsWith(".png")) mime = "image/png";
                    if (name.endsWith(".svg")) mime = "image/svg+xml";
                    return new WebResourceResponse(mime,mime.startsWith("text/") ? "UTF-8" : null,getAssets().open(name));
                } catch (IOException ignored) { }
            }
            return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",
                Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));
        }
    }
    private final Assets assets = new Assets();

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (saved != null) {
            shot = saved.getParcelable("shot");
            initialized = saved.getBoolean("consumed");
        }
        view=new WebView(this);
        setContentView(view);
        if (android.os.Build.VERSION.SDK_INT >= 35) {
            view.setOnApplyWindowInsetsListener((v,insets)->{
                android.graphics.Insets s=insets.getInsets(WindowInsets.Type.systemBars() |
                    WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(s.left,s.top,s.right,s.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        WebSettings settings=view.getSettings();
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        view.setWebViewClient(assets);
        view.addJavascriptInterface(new Bridge(),"ShiziAndroid");
        view.loadUrl(BASE+"index.html");
    }

    private void notifyFailure() {
        runOnUiThread(()->{
            if (!isDestroyed()) Toast.makeText(this,R.string.unavailable,Toast.LENGTH_SHORT).show();
        });
    }

    private void launch(Intent intent,int request) {
        try { startActivityForResult(intent,request); }
        catch (RuntimeException ex) { if(request==PHOTO)cleanUpShot(); notifyFailure(); }
    }
    private void cleanUpShot() {
        if(shot==null)return;
        revokeUriPermission(shot,GRANT);
        ShotProvider.file(this,shot).delete();
        shot=null;
    }

    private final class Bridge {
        @JavascriptInterface public void ready() {
            runOnUiThread(()->{
                if (initialized) return;
                initialized=true;
                Intent in=getIntent();
                if(!Intent.ACTION_SEND.equals(in.getAction()))return;
                try {
                    Uri uri=in.getParcelableExtra(Intent.EXTRA_STREAM);
                    if(uri==null && in.getClipData()!=null && in.getClipData().getItemCount()>0)
                        uri=in.getClipData().getItemAt(0).getUri();
                    read(uri,false);
                } catch(RuntimeException ex){notifyFailure();}
            });
        }
        @JavascriptInterface public void gallery() {
            runOnUiThread(()->launch(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE).setType("image/*"),PICK));
        }
        @JavascriptInterface public void camera() {
            runOnUiThread(()->{
                cleanUpShot();
                shot=ShotProvider.create();
                Intent intent=new Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT,shot).addFlags(GRANT);
                intent.setClipData(ClipData.newRawUri("GlyphSkiff",shot));
                launch(intent,PHOTO);
            });
        }
        @JavascriptInterface public void copy(String value) {
            runOnUiThread(()->getSystemService(ClipboardManager.class).setPrimaryClip(ClipData.newPlainText("GlyphSkiff",value)));
        }
        @JavascriptInterface public void save(String value) {
            runOnUiThread(()->{
                exportText=value;
                launch(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("text/plain").putExtra(Intent.EXTRA_TITLE,"GlyphSkiff.txt"),SAVE);
            });
        }
    }

    private void read(Uri uri,boolean photo) {
        if(uri==null || !"content".equals(uri.getScheme()) || (!photo && ShotProvider.AUTH.equals(uri.getAuthority()))){
            notifyFailure();return;
        }
        io.submit(()->{
            try (InputStream in=getContentResolver().openInputStream(uri)) {
                ByteArrayOutputStream bytes=new ByteArrayOutputStream();
                byte[] chunk=new byte[32768];
                for(int count; (count=in.read(chunk))!=-1; ){
                    if(bytes.size()+count>20000000)throw new IOException();
                    bytes.write(chunk,0,count);
                }
                ImageDecoder.Source src=ImageDecoder.createSource(ByteBuffer.wrap(bytes.toByteArray()));
                Bitmap b=ImageDecoder.decodeBitmap(src,(decoder,info,source)->{
                    decoder.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
                    int w=info.getSize().getWidth(),h=info.getSize().getHeight();
                    double scale=Math.min(1.0,2680.0/Math.max(w,h));
                    decoder.setTargetSize(Math.max(1,(int)(w*scale)),Math.max(1,(int)(h*scale)));
                });
                bytes.reset();
                android.graphics.Bitmap opaque=Bitmap.createBitmap(b.getWidth(),b.getHeight(),Bitmap.Config.ARGB_8888);
                android.graphics.Canvas canvas=new android.graphics.Canvas(opaque);
                canvas.drawColor(android.graphics.Color.WHITE);
                canvas.drawBitmap(b,0,0,null);
                b.recycle();
                if (!opaque.compress(Bitmap.CompressFormat.JPEG,96,bytes))throw new IOException();
                opaque.recycle();
                byte[] result=bytes.toByteArray();
                runOnUiThread(()->{if(!isDestroyed())assets.offer(result);});
            } catch(Exception e){ notifyFailure(); }
            finally { if(photo)runOnUiThread(()->{if(uri.equals(shot))cleanUpShot();}); }
        });
    }

    @Override protected void onActivityResult(int request,int code,Intent data) {
        super.onActivityResult(request,code,data);
        if (request==PHOTO) {
            if(code==RESULT_OK && shot!=null)read(shot,true);
            else cleanUpShot();
        } else if(request==PICK && code==RESULT_OK && data!=null)read(data.getData(),false);
        else if(request==SAVE) {
            String text=exportText;
            exportText=null;
            if (code!=RESULT_OK || data==null || data.getData()==null)return;
            Uri uri=data.getData();
            if(text==null || !"content".equals(uri.getScheme())) {notifyFailure();return;}
            io.submit(()->{
                try (OutputStream out=getContentResolver().openOutputStream(uri,"wt")){
                    out.write(text.getBytes(StandardCharsets.UTF_8));
                }catch(Exception e){notifyFailure();}
            });
        }
    }
    @Override protected void onSaveInstanceState(Bundle out) {
        out.putParcelable("shot",shot);
        out.putBoolean("consumed",initialized);
        super.onSaveInstanceState(out);
    }
    @Override protected void onDestroy() {
        if(isFinishing())cleanUpShot();
        io.shutdownNow();
        view.destroy();
        super.onDestroy();
    }
}
