package PACK_PACKAGE;
import android.app.Activity;
import android.content.*;
import android.graphics.*;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.widget.*;
import java.io.File;
import java.util.Arrays;

public class BannerPicker extends Activity {
 @Override public void onCreate(Bundle state){
  super.onCreate(state);
  setResult(RESULT_CANCELED);
  LinearLayout list=new LinearLayout(this);list.setOrientation(LinearLayout.VERTICAL);list.setPadding(32,24,32,24);
  TextView heading=new TextView(this);heading.setText("Original 4K TV banners");heading.setTextSize(24);list.addView(heading);
  File[] files=new File(getFilesDir(),"native-banners").listFiles((dir,name)->name.matches("[a-z0-9_]+_v1\\.png"));
  if(files==null||files.length==0){heading.setText("No cached banners. Open Android TV Icons 4K and scan first.");}
  else{
   Arrays.sort(files);
   for(File f:files){
    LinearLayout row=new LinearLayout(this);row.setOrientation(LinearLayout.HORIZONTAL);row.setGravity(android.view.Gravity.CENTER_VERTICAL);row.setPadding(12,12,12,12);
    ImageView image=new ImageView(this);BitmapFactory.Options opt=new BitmapFactory.Options();opt.inSampleSize=8;image.setImageBitmap(BitmapFactory.decodeFile(f.getAbsolutePath(),opt));image.setScaleType(ImageView.ScaleType.FIT_CENTER);row.addView(image,new LinearLayout.LayoutParams(320,180));
    TextView label=new TextView(this);label.setText(f.getName().replaceFirst("_[0-9a-f]+_[0-9]+_v1\\.png$","").replace('_',' '));label.setTextSize(16);row.addView(label,new LinearLayout.LayoutParams(0,-2,1));
    android.util.TypedValue background=new android.util.TypedValue();getTheme().resolveAttribute(android.R.attr.selectableItemBackground,background,true);row.setBackgroundResource(background.resourceId);
    row.setFocusable(true);row.setClickable(true);row.setOnClickListener(v->choose(f));list.addView(row);if(list.getChildCount()==2)row.requestFocus();
   }
  }
  ScrollView scroll=new ScrollView(this);scroll.addView(list);setContentView(scroll);
 }
 private void choose(File file){
  Uri uri=Uri.parse("content://"+getPackageName()+".updates/banner/"+file.getName());
  Intent result=new Intent();result.setDataAndType(uri,"image/png");result.setClipData(ClipData.newRawUri("Original TV banner",uri));result.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
  setResult(RESULT_OK,result);finish();
 }
}
