package io.github.firebrandrecomp.gargoylesquest;

import android.content.ActivityNotFoundException;
import android.content.BroadcastReceiver;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.net.Uri;
import android.os.Build;
import android.util.Log;
import android.widget.Toast;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import org.libsdl.app.SDLActivity;

/** SDL's window, and Android's file chooser for the player's ROM and the DX patch. Built with Claude, from Anthropic, under the maintainer's supervision. MIT. */
public class MainActivity extends SDLActivity {
    private static final int CHOOSE = 77, LIMIT = 1 << 20;

    @Override protected String[] getLibraries() { return new String[] {"SDL2", "main"}; }
    @Override protected String[] getArguments() { return new String[] {"--data-dir", getFilesDir().getAbsolutePath() + "/"}; }

    /** SDL 2.32 listens for USB devices without saying whether other apps may call: Android 14 ends an app for that. Nobody else may. */
    @Override public Intent registerReceiver(BroadcastReceiver r, IntentFilter f) {
        return Build.VERSION.SDK_INT >= 33 ? super.registerReceiver(r, f, Context.RECEIVER_NOT_EXPORTED) : super.registerReceiver(r, f);
    }

    /** Called from host/main.c, not on the main thread. */
    public void chooseFiles() {
        runOnUiThread(() -> {
            Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
            try { startActivityForResult(i, CHOOSE); }
            catch (ActivityNotFoundException e) { Toast.makeText(this, "This device has no file chooser", Toast.LENGTH_LONG).show(); }
        });
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != CHOOSE || result != RESULT_OK || data == null) return;
        final List<Uri> all = new ArrayList<>(); ClipData c = data.getClipData();
        if (c != null) for (int k = 0; k < c.getItemCount(); k++) all.add(c.getItemAt(k).getUri());
        else if (data.getData() != null) all.add(data.getData());
        new Thread(() -> {
            List<String> rom = new ArrayList<>(), dx = new ArrayList<>(); File in = new File(getFilesDir(), "in"); in.mkdirs();
            for (Uri u : all) {
                byte[] b = read(u);
                if (b == null) { runOnUiThread(() -> Toast.makeText(this, "The file cannot be read", Toast.LENGTH_LONG).show()); continue; }
                /* by what is in it, not by its name: the DX patch, a finished DX file, or what should be the ROM */
                boolean patch = b.length > 5 && b[0] == 'P' && b[1] == 'A' && b[2] == 'T' && b[3] == 'C' && b[4] == 'H', done = b.length == 262144;
                File f = new File(in, patch ? "chosen.ips" : done ? "chosen.gbc" : "chosen.gb");
                try (FileOutputStream o = new FileOutputStream(f)) { o.write(b); } catch (Exception e) { Log.w("GargoylesQuest", e); continue; }
                (patch || done ? dx : rom).add(f.getAbsolutePath());
            }
            for (String p : rom) SDLActivity.onNativeDropFile(p);        /* the ROM first: the patch needs it */
            for (String p : dx) SDLActivity.onNativeDropFile(p);
        }).start();
    }

    private byte[] read(Uri u) {
        try (InputStream s = getContentResolver().openInputStream(u); ByteArrayOutputStream o = new ByteArrayOutputStream()) {
            if (s == null) return null;
            byte[] b = new byte[65536]; int n;
            while ((n = s.read(b)) > 0 && o.size() <= LIMIT) o.write(b, 0, n);      /* larger files are not it, whatever follows */
            return o.toByteArray();
        } catch (Exception e) { Log.w("GargoylesQuest", e); return null; }
    }

    /** The program's variables live as long as the process: the next start needs a new one. */
    @Override protected void onDestroy() { boolean end = isFinishing(); super.onDestroy(); if (end) System.exit(0); }
}
