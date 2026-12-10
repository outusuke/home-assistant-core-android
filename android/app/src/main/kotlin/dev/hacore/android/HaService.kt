package dev.hacore.android

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.graphics.drawable.Icon
import android.os.IBinder
import android.os.Process
import android.system.OsConstants
import android.util.Log
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform

class HaService : Service() {
    private var worker: Thread? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
            // HA traps SIGTERM and shuts down cleanly, like `hass` does on Termux
            if (worker != null) Process.sendSignal(Process.myPid(), OsConstants.SIGTERM)
            return START_NOT_STICKY
        }
        val channel = NotificationChannel("ha", "Home Assistant", NotificationManager.IMPORTANCE_LOW)
        getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        val notification = Notification.Builder(this, "ha")
            .setContentTitle("Home Assistant is running")
            .setSmallIcon(android.R.drawable.stat_notify_sync)
            .setOngoing(true)
            .setContentIntent(
                PendingIntent.getActivity(
                    this,
                    0,
                    Intent(this, MainActivity::class.java)
                        .setAction(Intent.ACTION_MAIN)
                        .addCategory(Intent.CATEGORY_LAUNCHER)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED),
                    PendingIntent.FLAG_IMMUTABLE,
                )
            )
            .addAction(
                Notification.Action.Builder(
                    Icon.createWithResource(this, android.R.drawable.ic_menu_close_clear_cancel),
                    "Stop",
                    PendingIntent.getService(
                        this,
                        0,
                        Intent(this, HaService::class.java).setAction(ACTION_STOP),
                        PendingIntent.FLAG_IMMUTABLE,
                    ),
                ).build()
            )
            .build()
        startForeground(1, notification)

        if (worker == null) {
            // Python starts on this thread so HA's event loop runs on the interpreter's main thread
            worker = Thread({
                try {
                    if (!Python.isStarted()) Python.start(AndroidPlatform(this))
                    val configDir = filesDir.resolve("config").absolutePath
                    val exitCode = Python.getInstance().getModule("ha_service").callAttr("run", configDir).toInt()
                    // HA asks for a restart with 100; a fresh process is needed and START_STICKY brings it back
                    if (exitCode != 100) stopSelf()
                    Process.killProcess(Process.myPid())
                } catch (e: Exception) {
                    Log.e("HaService", "Home Assistant stopped", e)
                }
            }, "home-assistant").also { it.start() }
        }
        return START_STICKY
    }

    companion object {
        const val ACTION_STOP = "dev.hacore.android.STOP"
    }
}
