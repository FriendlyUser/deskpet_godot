package com.friendlyuser.buddynotify;

import android.app.AlarmManager;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import java.util.Calendar;
import java.util.HashSet;
import java.util.Set;

/**
 * NOTIFICATIONS FOR REMINDERS ON ANDROID: what the app (app/phone_notifications.gd) calls.
 *
 * A phone does not run an app that is out of sight, so a reminder that comes due then cannot be
 * said by a mate. Before it goes out of sight the app asks Android to wake this little library
 * at each reminder's time ({@link #schedule}); Android then starts {@link NotifyReceiver}, which
 * puts up a notification. Tapping that opens the app, and a mate says the reminder.
 *
 * Everything here takes whole numbers and text only, so that Godot's JavaClassWrapper has nothing
 * to guess at. The times are given as the phone's own clock shows them (year, month, day, hour,
 * minute, second), and Android's calendar works out the moment, daylight saving and all.
 *
 * The alarms are the ordinary kind (AlarmManager.setAndAllowWhileIdle): they need no permission,
 * and Android may deliver them a few minutes late, later still on a phone that has lain idle.
 * They are forgotten when the phone is restarted, until the app is next opened.
 */
public final class Notify {
    static final String PREFS = "buddy_notify";
    static final String IDS = "ids";
    static final String SHOWN = "shown";
    static final String CHANNEL = "reminders";
    static final String ACTION = "com.friendlyuser.buddynotify.SHOW";

    /** The app, as {@link NotifyStart} found it when the app's process started. */
    static volatile Context app;

    private Notify() {
    }

    /** True once the library knows the app it is part of: always, by the time Godot runs. */
    public static boolean ready() {
        return app != null;
    }

    /**
     * True if Android would show a notification of this app's now: the user has allowed them
     * (asked for on Android 13 and later) and has not switched them off in the system's settings.
     */
    public static boolean allowed() {
        Context context = app;
        if (context == null) {
            return false;
        }
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        return manager != null && manager.areNotificationsEnabled();
    }

    /**
     * Asks Android to put up a notification at a time on the phone's own clock. A time that has
     * gone by is as soon as Android gets to it. Asking again with the same id replaces what was
     * asked. Returns "" or what went wrong.
     *
     * @param id      the notification's number (and the alarm's): one for each reminder
     * @param month   1 to 12
     * @param title   what the notification says first: the reminder
     * @param text    what it says under that
     * @param channel the name Android's settings show for this kind of notification
     */
    public static String schedule(int id, int year, int month, int day, int hour, int minute, int second,
            String title, String text, String channel) {
        Context context = app;
        if (context == null) {
            return "not ready";
        }
        try {
            Calendar when = Calendar.getInstance();
            when.clear();
            when.set(year, month - 1, day, hour, minute, second);
            AlarmManager alarms = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
            if (alarms == null) {
                return "no alarms";
            }
            alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, when.getTimeInMillis(), alarm(context, id, title, text, channel));
            remember(context, id, true);
            return "";
        } catch (RuntimeException problem) {
            return String.valueOf(problem);
        }
    }

    /** Takes back every alarm that was asked for and has not gone off. Returns how many. */
    public static int cancelAll() {
        Context context = app;
        if (context == null) {
            return 0;
        }
        int count = 0;
        try {
            AlarmManager alarms = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
            for (String id : new HashSet<>(ids(context))) {
                if (alarms != null) {
                    alarms.cancel(alarm(context, Integer.parseInt(id), "", "", ""));
                }
                count++;
            }
            context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().remove(IDS).apply();
        } catch (RuntimeException problem) {
            // (Nothing to be done about it: what is left goes off, and the app shows what is due.)
        }
        return count;
    }

    /** How many alarms are waiting to go off. */
    public static int waiting() {
        Context context = app;
        return context == null ? 0 : ids(context).size();
    }

    /**
     * Takes down the notifications that are up: the app is in front, and a mate says them.
     *
     * Only this library's own are taken down, one by one: the app may have others up, such as the
     * floating mate's (see android_plugin/), which a cancelAll would take away too.
     */
    public static void clearShown() {
        Context context = app;
        if (context == null) {
            return;
        }
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager != null) {
            for (String id : new HashSet<>(shown(context))) {
                try {
                    manager.cancel(Integer.parseInt(id));
                } catch (NumberFormatException notANumber) {
                    // (Not one of ours: left alone.)
                }
            }
        }
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().remove(SHOWN).apply();
    }

    // What Android hands NotifyReceiver when the alarm goes off. (Two of these are the same alarm
    // to Android when their number is: what they say does not count.)
    static PendingIntent alarm(Context context, int id, String title, String text, String channel) {
        Intent intent = new Intent(context, NotifyReceiver.class);
        intent.setAction(ACTION);
        intent.putExtra("id", id);
        intent.putExtra("title", title);
        intent.putExtra("text", text);
        intent.putExtra("channel", channel);
        return PendingIntent.getBroadcast(context, id, intent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    static Set<String> ids(Context context) {
        Set<String> kept = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getStringSet(IDS, null);
        return kept == null ? new HashSet<String>() : kept;
    }

    static void remember(Context context, int id, boolean waiting) {
        SharedPreferences prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        Set<String> ids = new HashSet<>(ids(context));
        if (waiting) {
            ids.add(String.valueOf(id));
        } else {
            ids.remove(String.valueOf(id));
        }
        prefs.edit().putStringSet(IDS, ids).apply();
    }

    /** The notifications this library has put up and not taken down yet. */
    static Set<String> shown(Context context) {
        Set<String> kept = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getStringSet(SHOWN, null);
        return kept == null ? new HashSet<String>() : kept;
    }

    /** Writes down that the notification [id] is up (or is not any more). */
    static void rememberShown(Context context, int id, boolean up) {
        SharedPreferences prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        Set<String> ids = new HashSet<>(shown(context));
        if (up) {
            ids.add(String.valueOf(id));
        } else {
            ids.remove(String.valueOf(id));
        }
        prefs.edit().putStringSet(SHOWN, ids).apply();
    }
}
