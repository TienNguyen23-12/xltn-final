package vn.xltn.loachuyentien;

import android.content.Context;
import android.content.SharedPreferences;

import java.util.HashSet;
import java.util.Set;
import java.util.TreeSet;

/** Cài đặt lưu trên máy: địa chỉ máy chủ, app đã gửi thông báo, app được phép đọc. */
final class Settings {
    private static final String SERVER = "server";
    private static final String SEEN = "seen";
    static final String ALLOWED = "allowed";
    private static final String LOG = "log";

    private final SharedPreferences store;

    Settings(Context context) {
        store = context.getSharedPreferences("settings", Context.MODE_PRIVATE);
    }

    String server() {
        return store.getString(SERVER, "");
    }

    void setServer(String address) {
        String value = address.trim().replaceAll("/+$", "");
        if (!value.isEmpty() && !value.startsWith("http")) {
            value = "http://" + value;
        }
        store.edit().putString(SERVER, value).apply();
    }

    /** Chỉ lưu tên gói của app, không lưu nội dung thông báo. */
    void addSeen(String packageName) {
        Set<String> seen = seen();
        if (seen.add(packageName)) {
            store.edit().putStringSet(SEEN, seen).apply();
        }
    }

    Set<String> seen() {
        return new TreeSet<>(store.getStringSet(SEEN, new HashSet<>()));
    }

    boolean isAllowed(String packageName) {
        return store.getStringSet(ALLOWED, new HashSet<>()).contains(packageName);
    }

    void setAllowed(String packageName, boolean allowed) {
        Set<String> packages = new HashSet<>(store.getStringSet(ALLOWED, new HashSet<>()));
        if (allowed) {
            packages.add(packageName);
        } else {
            packages.remove(packageName);
        }
        store.edit().putStringSet(ALLOWED, packages).apply();
    }

    String log() {
        return store.getString(LOG, "");
    }

    synchronized void addLog(String line) {
        String time = java.text.DateFormat.getTimeInstance().format(new java.util.Date());
        String[] old = log().split("\n");
        StringBuilder text = new StringBuilder(time + "  " + line);
        for (int i = 0; i < Math.min(old.length, 19); i++) {
            text.append("\n").append(old[i]);
        }
        store.edit().putString(LOG, text.toString()).apply();
    }

    SharedPreferences raw() {
        return store;
    }
}
