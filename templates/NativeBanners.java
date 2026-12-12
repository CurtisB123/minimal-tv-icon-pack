package PACK_PACKAGE;
import android.content.*;
import android.content.pm.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.Build;
import java.io.*;
import java.util.*;
import java.util.zip.*;
import org.json.*;

public final class NativeBanners {
 public interface Progress {void update(String s);}
 private final Context context;
 private final PackageManager pm;
 private final File cache;
 public NativeBanners(Context c){context=c.getApplicationContext();pm=context.getPackageManager();cache=new File(context.getFilesDir(),"native-banners");cache.mkdirs();}
 public File scan(Progress progress)throws Exception{
  Intent intent=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LEANBACK_LAUNCHER);
  List<ResolveInfo> apps=new ArrayList<>(pm.queryIntentActivities(intent,0));
  // Include system/settings and other apps that expose a regular launcher activity.
  apps.addAll(pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),0));
  Set<String> seen=new HashSet<>(), live=new HashSet<>();
  JSONObject report=new JSONObject(); JSONObject mappings=new JSONObject();
  File output=new File(context.getCacheDir(),"native-tv-banners.zip");
  File temp=new File(context.getCacheDir(),"native-tv-banners.tmp");
  int done=0,missing=0;
  try(ZipOutputStream zip=new ZipOutputStream(new BufferedOutputStream(new FileOutputStream(temp)))){
   for(ResolveInfo entry:apps){
    ActivityInfo info=entry.activityInfo;if(info==null||info.packageName.equals(context.getPackageName()))continue;
    String component=info.packageName+"/"+info.name;
    if(!seen.add(component))continue;
    progress.update("Reading original banner: "+info.packageName);
    JSONObject item=new JSONObject();
    try{
     Drawable d=info.loadBanner(pm);
     if(d==null)d=info.applicationInfo.loadBanner(pm);
     if(d==null){item.put("status","No native TV banner");missing++;report.put(component,item);continue;}
     PackageInfo pi=pm.getPackageInfo(info.packageName,0);
     String key=component.replaceAll("[^A-Za-z0-9]","_").toLowerCase(Locale.ROOT)+"_"+Integer.toHexString(component.hashCode());
     String filename=key+"_"+pi.lastUpdateTime+"_v1.png";
     File file=new File(cache,filename);
     int sw=d.getIntrinsicWidth(),sh=d.getIntrinsicHeight();
     if(d instanceof BitmapDrawable){Bitmap b=((BitmapDrawable)d).getBitmap();sw=b.getWidth();sh=b.getHeight();}
     item.put("source_width",sw);item.put("source_height",sh);item.put("drawable_type",d.getClass().getSimpleName());
     if(!file.isFile()){
      // Fit the original aspect ratio; do not crop, stretch or invent background artwork.
      float ratio=sw>0&&sh>0?(float)sw/sh:16f/9f;
      int w=3840,h=2160;
      if(ratio>16f/9f)h=Math.max(1,Math.round(w/ratio));else w=Math.max(1,Math.round(h*ratio));
      Bitmap bitmap=Bitmap.createBitmap(3840,2160,Bitmap.Config.ARGB_8888);
      try{
       Canvas canvas=new Canvas(bitmap);
       if(d instanceof BitmapDrawable)((BitmapDrawable)d).setFilterBitmap(true);
       d.setBounds((3840-w)/2,(2160-h)/2,(3840+w)/2,(2160+h)/2);
       d.draw(canvas);
       File part=new File(cache,filename+".tmp");
       try(FileOutputStream stream=new FileOutputStream(part)){if(!bitmap.compress(Bitmap.CompressFormat.PNG,100,stream))throw new IOException("PNG encoding failed");}
       if(!part.renameTo(file))throw new IOException("Cache write failed");
      }finally{bitmap.recycle();}
     }
     live.add(filename);
     zip.putNextEntry(new ZipEntry("banners/"+key+".png"));
     try(InputStream in=new FileInputStream(file)){byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1)zip.write(buf,0,n);}
     zip.closeEntry();
     JSONArray aliases=new JSONArray();aliases.put(component);aliases.put(info.packageName);
     mappings.put(key,aliases);
     item.put("status","Exported");item.put("output_width",3840);item.put("output_height",2160);done++;
    }catch(Exception e){item.put("status","Failed: "+e.toString());missing++;}
    report.put(component,item);
   }
   write(zip,"mappings.json",mappings.toString(2));
   write(zip,"report.json",report.toString(2));
  }
  if(!temp.renameTo(output))throw new IOException("Could not save export");
  File[] old=cache.listFiles();if(old!=null)for(File f:old)if(!live.contains(f.getName()))f.delete();
  progress.update("Original banners ready: "+done+"; unavailable: "+missing+". Export ZIP to use or inspect.");
  return output;
 }
 private static void write(ZipOutputStream z,String name,String value)throws IOException{z.putNextEntry(new ZipEntry(name));z.write(value.getBytes("UTF-8"));z.closeEntry();}
}
