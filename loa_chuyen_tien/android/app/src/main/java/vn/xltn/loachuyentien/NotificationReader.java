package vn.xltn.loachuyentien;

import android.app.Notification;
import android.os.Bundle;
import android.os.SystemClock;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;

/** Android gọi lớp này mỗi khi có thông báo mới, sau khi người dùng cấp quyền. */
public class NotificationReader extends NotificationListenerService {
    private static final long REPEAT_MS = 10_000;

    private String lastText = "";
    private long lastTime;

    @Override
    public void onNotificationPosted(StatusBarNotification posted) {
        String packageName = posted.getPackageName();
        Notification notification = posted.getNotification();
        if ((notification.flags & Notification.FLAG_GROUP_SUMMARY) != 0) {
            return;
        }

        Settings settings = new Settings(this);
        settings.addSeen(packageName);
        // Chỉ đọc nội dung của những app người dùng đã đánh dấu
        if (!settings.isAllowed(packageName)) {
            return;
        }

        String text = readText(notification.extras);
        long now = SystemClock.elapsedRealtime();
        // Một thông báo có thể được app cập nhật nhiều lần liền nhau
        if (text.isEmpty() || (text.equals(lastText) && now - lastTime < REPEAT_MS)) {
            return;
        }
        lastText = text;
        lastTime = now;
        Announcer.announce(this, text);
    }

    private static String readText(Bundle extras) {
        CharSequence title = extras.getCharSequence(Notification.EXTRA_TITLE);
        CharSequence body = extras.getCharSequence(Notification.EXTRA_BIG_TEXT);
        if (body == null) {
            body = extras.getCharSequence(Notification.EXTRA_TEXT);
        }
        return ((title == null ? "" : title) + "\n" + (body == null ? "" : body)).trim();
    }
}
