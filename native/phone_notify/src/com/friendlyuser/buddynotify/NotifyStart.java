package com.friendlyuser.buddynotify;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;

/**
 * Tells {@link Notify} which app it is part of. Android makes every content provider an app
 * declares as the app's process starts, before anything else of the app runs, and hands it the
 * app: that is all this one is for. It provides nothing, and no other app can reach it.
 */
public final class NotifyStart extends ContentProvider {
    @Override
    public boolean onCreate() {
        if (getContext() != null) {
            Notify.app = getContext().getApplicationContext();
        }
        return true;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] selectionArgs, String sortOrder) {
        return null;
    }

    @Override
    public String getType(Uri uri) {
        return null;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        return null;
    }

    @Override
    public int delete(Uri uri, String selection, String[] selectionArgs) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] selectionArgs) {
        return 0;
    }
}
