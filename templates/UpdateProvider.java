package PACK_PACKAGE;
import android.content.*;
import android.database.*;
import android.net.Uri;
import android.os.*;
import java.io.*;
public class UpdateProvider extends ContentProvider {
 public boolean onCreate(){return true;}
 public String getType(Uri u){return "/native-tv-banners.zip".equals(u.getPath())?"application/zip":"application/vnd.android.package-archive";}
 public ParcelFileDescriptor openFile(Uri u,String mode)throws FileNotFoundException{if(!"r".equals(mode)||(!"/update.apk".equals(u.getPath())&&!"/native-tv-banners.zip".equals(u.getPath())))throw new FileNotFoundException();return ParcelFileDescriptor.open(new File(getContext().getCacheDir(),"/native-tv-banners.zip".equals(u.getPath())?"native-tv-banners.zip":"update.apk"),ParcelFileDescriptor.MODE_READ_ONLY);}
 public Cursor query(Uri u,String[] p,String s,String[] a,String sort){MatrixCursor c=new MatrixCursor(new String[]{"_display_name","_size"});File f=new File(getContext().getCacheDir(),"update.apk");c.addRow(new Object[]{f.getName(),f.length()});return c;}
 public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
 public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
 public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
}
