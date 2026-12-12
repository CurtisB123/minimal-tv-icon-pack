package PACK_PACKAGE;
import android.content.*;
import android.database.*;
import android.net.Uri;
import android.os.*;
import java.io.*;
public class UpdateProvider extends ContentProvider {
 public boolean onCreate(){return true;}
 private File resolve(Uri u)throws FileNotFoundException{
  String p=u.getPath();
  if("/update.apk".equals(p))return new File(getContext().getCacheDir(),"update.apk");
  if("/native-tv-banners.zip".equals(p))return new File(getContext().getCacheDir(),"native-tv-banners.zip");
  if(p!=null&&p.matches("/banner/[a-z0-9_]+_v1\\.png"))return new File(new File(getContext().getFilesDir(),"native-banners"),u.getLastPathSegment());
  throw new FileNotFoundException();
 }
 public String getType(Uri u){String p=u.getPath();return p!=null&&p.startsWith("/banner/")?"image/png":"/native-tv-banners.zip".equals(p)?"application/zip":"application/vnd.android.package-archive";}
 public ParcelFileDescriptor openFile(Uri u,String mode)throws FileNotFoundException{if(!"r".equals(mode))throw new FileNotFoundException();return ParcelFileDescriptor.open(resolve(u),ParcelFileDescriptor.MODE_READ_ONLY);}
 public Cursor query(Uri u,String[] p,String s,String[] a,String sort){
  String[] columns=p==null?new String[]{"_display_name","_size"}:p;MatrixCursor c=new MatrixCursor(columns);
  try{File f=resolve(u);if(!f.isFile())return c;Object[] values=new Object[columns.length];for(int i=0;i<columns.length;i++){if("_display_name".equals(columns[i]))values[i]=f.getName();else if("_size".equals(columns[i]))values[i]=f.length();}c.addRow(values);}catch(FileNotFoundException ignored){}return c;
 }
 public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
 public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
 public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
}
