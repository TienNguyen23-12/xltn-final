package vn.xltn.loachuyentien;

import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.os.SystemClock;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/** Gửi nội dung thông báo tới máy chủ Python rồi phát file WAV trả về ra loa ngoài. */
final class Announcer {
    // Một luồng duy nhất: hai khoản tiền đến sát nhau được đọc lần lượt, không chồng tiếng
    private static final ExecutorService QUEUE = Executors.newSingleThreadExecutor();

    // Tiếng "ting" của thông báo to hơn giọng đọc và kéo dài gần một giây: đợi nó kêu xong
    private static final long CHIME_MS = 1500;

    private Announcer() {
    }

    static void announce(Context context, String text) {
        Context app = context.getApplicationContext();
        long start = SystemClock.elapsedRealtime() + CHIME_MS;
        QUEUE.execute(() -> {
            Settings settings = new Settings(app);
            try {
                File wav = fetch(app, settings.server(), text);
                if (wav == null) {
                    settings.addLog("Bỏ qua: không phải tiền vào");
                    return;
                }
                Thread.sleep(Math.max(0, start - SystemClock.elapsedRealtime()));
                play(app, wav);
                settings.addLog("Đã đọc một khoản tiền vào");
            } catch (IOException | InterruptedException | IllegalArgumentException error) {
                settings.addLog("Lỗi: " + error.getMessage());
            }
        });
    }

    /** Trả về null khi máy chủ báo đây không phải tiền vào (HTTP 204). */
    private static File fetch(Context context, String server, String text) throws IOException {
        if (server.isEmpty()) {
            throw new IOException("chưa nhập địa chỉ máy chủ");
        }
        HttpURLConnection connection = (HttpURLConnection) new URL(server + "/noi").openConnection();
        try {
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(15000);
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type", "text/plain; charset=utf-8");
            try (OutputStream out = connection.getOutputStream()) {
                out.write(text.getBytes(StandardCharsets.UTF_8));
            }
            int status = connection.getResponseCode();
            if (status == HttpURLConnection.HTTP_NO_CONTENT) {
                return null;
            }
            if (status != HttpURLConnection.HTTP_OK) {
                throw new IOException("máy chủ trả về mã " + status);
            }
            File file = new File(context.getCacheDir(), "thong_bao.wav");
            try (InputStream in = connection.getInputStream();
                 OutputStream out = new FileOutputStream(file)) {
                byte[] buffer = new byte[8192];
                int count;
                while ((count = in.read(buffer)) > 0) {
                    out.write(buffer, 0, count);
                }
            }
            return file;
        } finally {
            connection.disconnect();
        }
    }

    private static void play(Context context, File file) throws IOException, InterruptedException {
        CountDownLatch finished = new CountDownLatch(1);
        MediaPlayer player = new MediaPlayer();
        try {
            player.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                    .build());
            player.setDataSource(file.getPath());
            player.setOnCompletionListener(p -> finished.countDown());
            player.setOnErrorListener((p, what, extra) -> {
                finished.countDown();
                return true;
            });
            player.prepare();
            AudioDeviceInfo speaker = builtInSpeaker(context);
            if (speaker != null) {
                player.setPreferredDevice(speaker);
            }
            player.start();
            finished.await(30, TimeUnit.SECONDS);
        } finally {
            player.release();
        }
    }

    /** Loa ngoài của điện thoại, kể cả khi đang nối tai nghe. */
    private static AudioDeviceInfo builtInSpeaker(Context context) {
        AudioManager manager = context.getSystemService(AudioManager.class);
        for (AudioDeviceInfo device : manager.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) {
            if (device.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER) {
                return device;
            }
        }
        return null;
    }
}
