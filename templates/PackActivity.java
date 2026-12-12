package PACK_PACKAGE;
import android.app.*;
import android.content.*;
import android.os.*;
import android.net.Uri;
import android.widget.*;
import android.content.pm.PackageManager;
import org.json.*;
import java.net.*;
import java.io.*;

public class PackActivity extends Activity {
 private TextView status;
 private Button check, install;
 private String download;
 private Button scan, export;
 private TextView bannerStatus;
 private File bannerZip;
 private volatile ServerSocket exportServer;
 private volatile Socket exportClient;
 private TextView networkStatus;
 private final String api="https://api.github.com/repos/CurtisB123/minimal-tv-icon-pack/releases/latest";
 private final String asset="minimal-tv-icons-PACK_STYLE.apk";
 @Override public void onCreate(Bundle state) {
  super.onCreate(state);
  LinearLayout layout=new LinearLayout(this);
  layout.setOrientation(LinearLayout.VERTICAL); layout.setPadding(48,32,48,32);
  TextView title=new TextView(this); title.setText("Android TV Icons 4K"); title.setTextSize(28); layout.addView(title);
  status=new TextView(this); status.setTextSize(20); status.setText("Installed: "+versionName()+" • Native banner scanner"); layout.addView(status);
  check=new Button(this); check.setText("Check for updates"); layout.addView(check);
  install=new Button(this); install.setText("Download and install update"); install.setEnabled(false); layout.addView(install);
  check.setOnClickListener(v->checkNow());
  install.setOnClickListener(v->downloadUpdate());
  bannerStatus=new TextView(this);bannerStatus.setText("Extract original installed app banners at 4K");layout.addView(bannerStatus);
  scan=new Button(this);scan.setText("Scan installed TV apps");layout.addView(scan);
  export=new Button(this);export.setText("Save ZIP to Downloads");export.setEnabled(false);layout.addView(export);
  scan.setOnClickListener(v->scanBanners());
  export.setOnClickListener(v->saveToDownloads());
  Button browse=new Button(this);browse.setText("Browse original 4K banners");layout.addView(browse);browse.setOnClickListener(v->startActivity(new Intent(this,BannerPicker.class)));
  networkStatus=new TextView(this);layout.addView(networkStatus);
  Button network=new Button(this);network.setText("Download ZIP over local network");layout.addView(network);
  network.setOnClickListener(v->startNetworkExport());
  Button stop=new Button(this);stop.setText("Stop network download");layout.addView(stop);stop.setOnClickListener(v->{stopNetworkExport();networkStatus.setText("Network download stopped.");});
  bannerZip=new File(getCacheDir(),"native-tv-banners.zip");export.setEnabled(bannerZip.isFile());
  ScrollView scroll=new ScrollView(this);scroll.addView(layout);setContentView(scroll); check.requestFocus();
  try { UpdateJob.schedule(this); } catch (RuntimeException e) { android.util.Log.w("MinimalTVIcons","Background scheduling unavailable",e); }
  checkNow();
  if(Build.VERSION.SDK_INT>=33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS")!=PackageManager.PERMISSION_GRANTED) { try { requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},72); } catch (RuntimeException e) { android.util.Log.w("MinimalTVIcons","Notification permission unavailable",e); } }
 }
 private void saveToDownloads(){
  if(bannerZip==null||!bannerZip.isFile()){bannerStatus.setText("Scan installed TV apps first.");return;}
  if(Build.VERSION.SDK_INT<29&&Build.VERSION.SDK_INT>=23&&checkSelfPermission("android.permission.WRITE_EXTERNAL_STORAGE")!=PackageManager.PERMISSION_GRANTED){
   requestPermissions(new String[]{"android.permission.WRITE_EXTERNAL_STORAGE"},93);return;
  }
  scan.setEnabled(false);export.setEnabled(false);
  new Thread(()->{
   Uri destination=null;
   File partial=null;
   boolean saved=false;
   try{
    if(Build.VERSION.SDK_INT>=29){
     ContentValues values=new ContentValues();
     values.put(android.provider.MediaStore.MediaColumns.DISPLAY_NAME,"native-tv-banners.zip");
     values.put(android.provider.MediaStore.MediaColumns.MIME_TYPE,"application/zip");
     values.put(android.provider.MediaStore.MediaColumns.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS+"/");
     values.put(android.provider.MediaStore.MediaColumns.IS_PENDING,1);
     destination=getContentResolver().insert(android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI,values);
     if(destination==null)throw new IOException("Could not create Downloads entry");
     try(InputStream in=new FileInputStream(bannerZip);OutputStream out=getContentResolver().openOutputStream(destination)){
      if(out==null)throw new IOException("Could not open Downloads entry");
      copyZip(in,out);
     }
     ContentValues ready=new ContentValues();ready.put(android.provider.MediaStore.MediaColumns.IS_PENDING,0);
     if(getContentResolver().update(destination,ready,null,null)!=1)throw new IOException("Could not publish Downloads entry");
     saved=true;
     String name="native-tv-banners.zip";
     try(android.database.Cursor cursor=getContentResolver().query(destination,new String[]{android.provider.MediaStore.MediaColumns.DISPLAY_NAME},null,null,null)){
      if(cursor!=null&&cursor.moveToFirst())name=cursor.getString(0);
     }catch(Exception ignored){}
     final String display=name;
     runOnUiThread(()->bannerStatus.setText("Saved: Download/"+display));
    }else{
     File dir=Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
     if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException("Cannot create Downloads folder");
     File target=new File(dir,"native-tv-banners.zip");
     for(int n=1;target.exists();n++)target=new File(dir,"native-tv-banners-"+n+".zip");
     partial=target;
     try(InputStream in=new FileInputStream(bannerZip);OutputStream out=new FileOutputStream(target)){copyZip(in,out);}
     saved=true;
     final String path=target.getAbsolutePath();
     runOnUiThread(()->bannerStatus.setText("Saved: "+path));
    }
   }catch(Exception e){
    if(!saved&&destination!=null)try{getContentResolver().delete(destination,null,null);}catch(Exception ignored){}
    if(!saved&&partial!=null)partial.delete();
    runOnUiThread(()->bannerStatus.setText("Save failed: "+e.getMessage()));
   }finally{runOnUiThread(()->{scan.setEnabled(true);export.setEnabled(true);});}
  }).start();
 }
 private static void copyZip(InputStream in,OutputStream out)throws IOException{
  byte[] buffer=new byte[65536];int n;while((n=in.read(buffer))!=-1)out.write(buffer,0,n);
 }
 @Override public void onRequestPermissionsResult(int request,String[] permissions,int[] results){
  super.onRequestPermissionsResult(request,permissions,results);
  if(request==93){if(results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED)saveToDownloads();else bannerStatus.setText("Storage permission required to save ZIP on this Android version.");}
 }
 private synchronized void stopNetworkExport(){
  try{if(exportServer!=null)exportServer.close();}catch(IOException ignored){}
  try{if(exportClient!=null)exportClient.close();}catch(IOException ignored){}
 }
 @Override protected void onStop(){stopNetworkExport();super.onStop();}
 private void startNetworkExport(){
  if(bannerZip==null||!bannerZip.isFile()){networkStatus.setText("Scan installed TV apps first.");return;}
  stopNetworkExport();
  final File file=bannerZip;
  try{
   InetAddress address=null;
   java.util.Enumeration<NetworkInterface> interfaces=NetworkInterface.getNetworkInterfaces();
   while(interfaces.hasMoreElements()&&address==null){
    NetworkInterface n=interfaces.nextElement();if(!n.isUp()||n.isLoopback())continue;
    java.util.Enumeration<InetAddress> addresses=n.getInetAddresses();
    while(addresses.hasMoreElements()){InetAddress ip=addresses.nextElement();if(ip instanceof Inet4Address&&ip.isSiteLocalAddress()){address=ip;break;}}
   }
   if(address==null)throw new IOException("No private IPv4 network address found");
   final ServerSocket server=new ServerSocket();server.bind(new InetSocketAddress(address,0));server.setSoTimeout(1000);exportServer=server;
   final String path="/"+java.util.UUID.randomUUID().toString()+"/native-tv-banners.zip";
   networkStatus.setText("On your PC or phone open: http://"+address.getHostAddress()+":"+server.getLocalPort()+path+" (5 minutes; keep this screen open)");
   new Thread(()->{
    long deadline=android.os.SystemClock.elapsedRealtime()+300000;
    boolean sent=false;
    try{
     while(!server.isClosed()&&android.os.SystemClock.elapsedRealtime()<deadline&&!sent){
      Socket accepted;try{accepted=server.accept();}catch(SocketTimeoutException e){continue;}
      try(Socket client=accepted){
       exportClient=client;client.setSoTimeout(3000);
       InputStream in=client.getInputStream();ByteArrayOutputStream header=new ByteArrayOutputStream();
       int ch;while(header.size()<4096&&(ch=in.read())!=-1&&ch!=10)header.write(ch);
       String request=header.toString("US-ASCII").trim();
       OutputStream out=client.getOutputStream();
       if(!request.equals("GET "+path+" HTTP/1.1")&&!request.equals("GET "+path+" HTTP/1.0")){
        out.write("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".getBytes("US-ASCII"));continue;
       }
       try(FileInputStream data=new FileInputStream(file)){
        out.write(("HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nContent-Disposition: attachment; filename=native-tv-banners.zip\r\nContent-Length: "+file.length()+"\r\nConnection: close\r\nCache-Control: no-store\r\n\r\n").getBytes("US-ASCII"));
        byte[] buf=new byte[65536];int count;while((count=data.read(buf))!=-1&&android.os.SystemClock.elapsedRealtime()<deadline)out.write(buf,0,count);
        out.flush();sent=count==-1;
       }
      }catch(IOException ignored){}finally{exportClient=null;}
     }
    }catch(IOException ignored){}finally{try{server.close();}catch(IOException ignored){}}
    final boolean success=sent;
    runOnUiThread(()->{if(exportServer==server)networkStatus.setText(success?"ZIP transferred. Network download closed.":"Network download expired or stopped.");});
   }).start();
  }catch(Exception e){networkStatus.setText("Network download unavailable: "+e.getMessage());}
 }
 private void scanBanners(){
  stopNetworkExport();
  scan.setEnabled(false);export.setEnabled(false);
  new Thread(()->{try{
   bannerZip=new NativeBanners(this).scan(s->runOnUiThread(()->bannerStatus.setText(s)));
   runOnUiThread(()->{scan.setEnabled(true);export.setEnabled(true);});
  }catch(Exception e){runOnUiThread(()->{bannerStatus.setText(e.toString());scan.setEnabled(true);});}}).start();
 }
 @Override protected void onActivityResult(int request,int result,Intent data){
  super.onActivityResult(request,result,data);
  if(request!=91||result!=RESULT_OK||data==null||data.getData()==null||bannerZip==null)return;
  Uri uri=data.getData();scan.setEnabled(false);export.setEnabled(false);
  new Thread(()->{try(InputStream in=new FileInputStream(bannerZip);OutputStream out=getContentResolver().openOutputStream(uri)){
   if(out==null)throw new IOException("Cannot open export destination");
   byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)out.write(b,0,n);
   runOnUiThread(()->bannerStatus.setText("Original 4K banners exported."));
  }catch(Exception e){runOnUiThread(()->bannerStatus.setText(e.toString()));}
  finally{runOnUiThread(()->{scan.setEnabled(true);export.setEnabled(true);});}}).start();
 }
 private String versionName(){try{return getPackageManager().getPackageInfo(getPackageName(),0).versionName;}catch(Exception e){return "unknown";}}
 static int installed(Context c)throws Exception{return c.getPackageManager().getPackageInfo(c.getPackageName(),0).versionCode;}
 static JSONObject latest()throws Exception{
  HttpURLConnection conn=(HttpURLConnection)new URL("https://api.github.com/repos/CurtisB123/minimal-tv-icon-pack/releases/latest").openConnection();
  conn.setConnectTimeout(15000); conn.setReadTimeout(15000); conn.setRequestProperty("Accept","application/vnd.github+json");
  try{int http=conn.getResponseCode();if(http!=200)throw new IOException("GitHub update check: HTTP "+http+(http==403||http==429?" (possible rate limit)":""));
   try(InputStream in=conn.getInputStream(); ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] b=new byte[4096];int n;while((n=in.read(b))!=-1)out.write(b,0,n);return new JSONObject(out.toString("UTF-8"));}
  }finally{conn.disconnect();}
 }
 static int releaseVersion(JSONObject r)throws Exception{return Integer.parseInt(r.getString("name").replace("Minimal TV Icons ","").trim());}
 private void checkNow(){
  check.setEnabled(false);install.setEnabled(false);status.setText("Checking GitHub…");
  new Thread(()->{try{
   JSONObject r=latest();int latest=releaseVersion(r);int current=installed(this);String url=null;
   JSONArray assets=r.getJSONArray("assets");for(int i=0;i<assets.length();i++){JSONObject item=assets.getJSONObject(i);if(asset.equals(item.getString("name")))url=item.getString("browser_download_url");}
   final String link=url;
   runOnUiThread(()->{download=link;status.setText("Installed: "+versionName()+" • Native banner scanner\n"+(latest>current?"Update available: "+latest:"Up to date"));install.setEnabled(latest>current&&link!=null);check.setEnabled(true);});
  }catch(Exception e){runOnUiThread(()->{status.setText("Installed: "+versionName()+"\n"+e.getMessage());check.setEnabled(true);});}}).start();
 }
 private void downloadUpdate(){
  if(download==null||!download.startsWith("https://github.com/CurtisB123/minimal-tv-icon-pack/releases/download/"))return;
  if(Build.VERSION.SDK_INT>=26&&!getPackageManager().canRequestPackageInstalls()){
   startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+getPackageName())));status.setText("Allow installs from this app, then select Download again.");return;
  }
  install.setEnabled(false);status.setText("Downloading update…");
  new Thread(()->{File target=new File(getCacheDir(),"update.apk");try{
   HttpURLConnection conn=(HttpURLConnection)new URL(download).openConnection();conn.setConnectTimeout(15000);conn.setReadTimeout(30000);
   try{if(conn.getResponseCode()!=200)throw new IOException("Download failed");
    try(InputStream in=conn.getInputStream();FileOutputStream out=new FileOutputStream(target)){byte[] b=new byte[8192];int n;long size=0;while((n=in.read(b))!=-1){size+=n;if(size>100*1024*1024)throw new IOException("APK too large");out.write(b,0,n);}}
   }finally{conn.disconnect();}
   android.content.pm.PackageInfo p=getPackageManager().getPackageArchiveInfo(target.getPath(),0);
   if(p==null||!getPackageName().equals(p.packageName)||p.versionCode<=installed(this))throw new IOException("Invalid update package");
   runOnUiThread(()->{try{Intent i=new Intent(Intent.ACTION_VIEW);i.setDataAndType(Uri.parse("content://"+getPackageName()+".updates/update.apk"),"application/vnd.android.package-archive");i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);startActivity(i);status.setText("Confirm installation in Android.");}catch(Exception e){status.setText(e.toString());}install.setEnabled(true);});
  }catch(Exception e){target.delete();runOnUiThread(()->{status.setText(e.toString());install.setEnabled(true);});}}).start();
 }
}
