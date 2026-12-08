package com.friendlyuser.buddynotify;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

/**
 * What Android starts when a reminder's alarm goes off (see {@link Notify}): it puts up the
 * notification. The app itself need not be running, and is not started by this.
 *
 * Tapping the notification opens the app as its icon does (or brings it to the front), and the
 * notification goes away. What the app then shows is its own business: a mate holds up the
 * reminder.
 */
public final class NotifyReceiver extends BroadcastReceiver {
    /**
     * What the app's Android plugin listens for (see android_plugin/): the floating mate hops and
     * holds up the same words, if it is out. Sent only to this app.
     */
    static final String ACTION_RANG = "org.godotengine.plugin.android.pocketbuddies.RANG";

    @Override
    public void onReceive(Context context, Intent intent) {
        if (context == null || intent == null || !Notify.ACTION.equals(intent.getAction())) {
            return;
        }
        try {
            int id = intent.getIntExtra("id", 0);
            String title = text(intent, "title");
            String text = text(intent, "text");
            String channel = text(intent, "channel");
            Notify.remember(context, id, false);
            // The one notification is put up here; the floating mate, if it is out, is told of
            // the same reminder rather than ringing for it itself.
            Intent rang = new Intent(ACTION_RANG);
            rang.setPackage(context.getPackageName());
            rang.putExtra("title", title);
            rang.putExtra("text", text);
            context.sendBroadcast(rang);
            NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
            if (manager == null) {
                return;
            }
            Notification.Builder builder;
            if (Build.VERSION.SDK_INT >= 26) {
                manager.createNotificationChannel(new NotificationChannel(Notify.CHANNEL,
                        channel.isEmpty() ? "Reminders" : channel, NotificationManager.IMPORTANCE_HIGH));
                builder = new Notification.Builder(context, Notify.CHANNEL);
            } else {
                builder = new Notification.Builder(context);
                builder.setPriority(Notification.PRIORITY_HIGH);
                builder.setDefaults(Notification.DEFAULT_ALL);
            }
            builder.setSmallIcon(icon(context));
            builder.setContentTitle(title);
            builder.setContentText(text);
            builder.setStyle(new Notification.BigTextStyle().bigText(text));
            builder.setCategory(Notification.CATEGORY_REMINDER);
            builder.setAutoCancel(true);
            builder.setShowWhen(true);
            Intent open = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
            if (open != null) {
                builder.setContentIntent(PendingIntent.getActivity(context, id, open,
                        PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
            }
            // (Without the user's leave Android simply does not show it.)
            manager.notify(id, builder.build());
            Notify.rememberShown(context, id, true);
        } catch (RuntimeException problem) {
            // (An alarm with nothing to show for it: the app shows what is due when it is next opened.)
        }
    }

    private static String text(Intent intent, String name) {
        String found = intent.getStringExtra(name);
        return found == null ? "" : found;
    }

    // The little picture beside the notification: this library's own bell, or Android's.
    private static int icon(Context context) {
        int own = context.getResources().getIdentifier("buddy_notify_icon", "drawable", context.getPackageName());
        return own != 0 ? own : android.R.drawable.ic_popup_reminder;
    }
}
