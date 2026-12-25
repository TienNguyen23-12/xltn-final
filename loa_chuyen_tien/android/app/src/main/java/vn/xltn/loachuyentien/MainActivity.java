package vn.xltn.loachuyentien;

import android.Manifest;
import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.text.InputType;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** Màn hình cài đặt: địa chỉ máy chủ, cấp quyền, chọn app ngân hàng, thử bằng thông báo giả. */
public class MainActivity extends Activity
        implements SharedPreferences.OnSharedPreferenceChangeListener {
    private static final String CHANNEL = "thu";
    private static final String SAMPLE = "TK 01xxx789|GD: +50,000VND|SD: 1,550,000VND|ND: thu loa";

    private Settings settings;
    private EditText server;
    private TextView permission;
    private LinearLayout apps;
    private TextView log;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        settings = new Settings(this);

        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        int space = Math.round(16 * getResources().getDisplayMetrics().density);
        page.setPadding(space, space, space, space);

        page.addView(label("1. Địa chỉ máy chủ (dòng \"Địa chỉ cho điện thoại\" trên laptop)"));
        server = new EditText(this);
        server.setHint("192.168.1.10:8000");
        server.setSingleLine();
        server.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        server.setText(settings.server());
        page.addView(server);
        page.addView(button("Lưu và đọc thử 50.000 đồng", v -> {
            settings.setServer(server.getText().toString());
            server.setText(settings.server());
            Announcer.announce(this, SAMPLE);
        }));

        page.addView(label("2. Quyền đọc thông báo"));
        permission = new TextView(this);
        page.addView(permission);
        page.addView(button("Mở cài đặt quyền", v ->
                startActivity(new Intent(android.provider.Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))));

        page.addView(label("3. Chọn app ngân hàng (app hiện ở đây sau khi gửi thông báo đầu tiên)"));
        apps = new LinearLayout(this);
        apps.setOrientation(LinearLayout.VERTICAL);
        page.addView(apps);

        page.addView(label("4. Thử bằng thông báo giả của chính app này"));
        page.addView(button("Gửi thông báo giả: +50.000 VND", v -> postSample()));

        page.addView(label("Nhật ký"));
        log = new TextView(this);
        page.addView(log);

        ScrollView scroll = new ScrollView(this);
        scroll.addView(page);
        setContentView(scroll);

        getSystemService(NotificationManager.class).createNotificationChannel(
                new NotificationChannel(CHANNEL, "Thông báo thử", NotificationManager.IMPORTANCE_DEFAULT));
    }

    @Override
    protected void onResume() {
        super.onResume();
        settings.raw().registerOnSharedPreferenceChangeListener(this);
        refresh();
    }

    @Override
    protected void onPause() {
        settings.raw().unregisterOnSharedPreferenceChangeListener(this);
        super.onPause();
    }

    @Override
    public void onSharedPreferenceChanged(SharedPreferences store, String key) {
        if (!Settings.ALLOWED.equals(key)) {  // ô vừa bấm đã đúng trạng thái, không cần vẽ lại
            runOnUiThread(this::refresh);
        }
    }

    private void refresh() {
        boolean granted = getSystemService(NotificationManager.class)
                .isNotificationListenerAccessGranted(new ComponentName(this, NotificationReader.class));
        permission.setText(granted ? "Đã cấp quyền" : "Chưa cấp quyền");
        log.setText(settings.log());

        apps.removeAllViews();
        for (String packageName : settings.seen()) {
            CheckBox box = new CheckBox(this);
            box.setText(appName(packageName));
            box.setChecked(settings.isAllowed(packageName));
            box.setOnCheckedChangeListener((view, checked) -> settings.setAllowed(packageName, checked));
            apps.addView(box);
        }
    }

    private String appName(String packageName) {
        PackageManager manager = getPackageManager();
        try {
            return manager.getApplicationLabel(manager.getApplicationInfo(packageName, 0)).toString();
        } catch (PackageManager.NameNotFoundException error) {
            return packageName;  // Android 11 trở lên có thể giấu tên app, khi đó hiện tên gói
        }
    }

    private void postSample() {
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1);
            return;
        }
        settings.setAllowed(getPackageName(), true);
        Notification notification = new Notification.Builder(this, CHANNEL)
                .setSmallIcon(android.R.drawable.ic_dialog_info)
                .setContentTitle("Biến động số dư (thử)")
                .setContentText(SAMPLE)
                .setStyle(new Notification.BigTextStyle().bigText(SAMPLE))
                .build();
        getSystemService(NotificationManager.class).notify((int) System.currentTimeMillis(), notification);
    }

    private TextView label(String text) {
        TextView view = new TextView(this);
        view.setText(text);
        view.setTextSize(16);
        view.setPadding(0, Math.round(20 * getResources().getDisplayMetrics().density), 0, 0);
        return view;
    }

    private Button button(String text, View.OnClickListener action) {
        Button view = new Button(this);
        view.setText(text);
        view.setAllCaps(false);
        view.setOnClickListener(action);
        return view;
    }
}
