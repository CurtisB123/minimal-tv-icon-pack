package PACK_PACKAGE;
import android.app.*;
import android.app.job.*;
import android.content.*;
import android.os.*;
public class UpdateJob extends JobService {
 static void schedule(Context c){JobScheduler s=(JobScheduler)c.getSystemService(Context.JOB_SCHEDULER_SERVICE);if(s.getPendingJob(71)==null)s.schedule(new JobInfo.Builder(71,new ComponentName(c,UpdateJob.class)).setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPeriodic(86400000L).setPersisted(true).build());}
 public boolean onStartJob(JobParameters p){new Thread(()->{try{if(PackActivity.releaseVersion(PackActivity.latest())>PackActivity.installed(this)){
 NotificationManager n=(NotificationManager)getSystemService(NOTIFICATION_SERVICE);
 if(Build.VERSION.SDK_INT>=26)n.createNotificationChannel(new NotificationChannel("updates","Icon updates",NotificationManager.IMPORTANCE_DEFAULT));
 PendingIntent pi=PendingIntent.getActivity(this,0,new Intent(this,PackActivity.class),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
 Notification.Builder b=Build.VERSION.SDK_INT>=26?new Notification.Builder(this,"updates"):new Notification.Builder(this);
 n.notify(71,b.setSmallIcon(android.R.drawable.stat_sys_download_done).setContentTitle("Minimal TV Icons update available").setContentText("Open to download and install").setContentIntent(pi).setAutoCancel(true).build());
 }}catch(Exception ignored){}finally{jobFinished(p,false);}}).start();return true;}
 public boolean onStopJob(JobParameters p){return true;}
}
