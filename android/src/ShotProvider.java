package io.github.yufengnigel.shizidesk;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.File;
import java.io.FileNotFoundException;
import java.util.UUID;

/** Give a camera app a temporary URI for one file, never the cache directory. */
public final class ShotProvider extends ContentProvider {
    static final String AUTH = "io.github.yufengnigel.shizidesk.shot";

    static Uri create() {
        return new Uri.Builder().scheme("content").authority(AUTH)
            .appendPath(UUID.randomUUID().toString() + ".jpg").build();
    }

    static File file(Context context, Uri uri) {
        String name = uri.getLastPathSegment();
        if (!AUTH.equals(uri.getAuthority()) || uri.getPathSegments().size() != 1 ||
                name == null || !name.matches("[0-9a-f-]{36}\\.jpg")) {
            throw new IllegalArgumentException("Invalid camera URI");
        }
        return new File(context.getCacheDir(), name);
    }

    @Override public boolean onCreate() { return true; }
    @Override public String getType(Uri uri) { return "image/jpeg"; }
    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        return ParcelFileDescriptor.open(file(getContext(), uri), ParcelFileDescriptor.parseMode(mode));
    }
    @Override public Cursor query(Uri uri, String[] columns, String where, String[] args, String order) {
        File f = file(getContext(), uri);
        if (columns == null) columns = new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};
        MatrixCursor cursor = new MatrixCursor(columns);
        MatrixCursor.RowBuilder row = cursor.newRow();
        for (String key : columns) {
            if (OpenableColumns.DISPLAY_NAME.equals(key)) row.add(f.getName());
            else if (OpenableColumns.SIZE.equals(key)) row.add(f.length());
            else row.add(null);
        }
        return cursor;
    }
    @Override public Uri insert(Uri uri, ContentValues values) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri uri, String where, String[] args) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri uri, ContentValues v, String where, String[] args) { throw new UnsupportedOperationException(); }
}
