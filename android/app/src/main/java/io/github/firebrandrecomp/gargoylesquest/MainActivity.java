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
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import org.libsdl.app.SDLActivity;

/** SDL's window, and Android's file chooser for the player's ROM and the DX patch. Built with Claude, from Anthropic, under the maintainer's supervision. MIT. */
public class MainActivity extends SDLActivity {
    private static final int CHOOSE = 77;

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
            Chosen c2 = new Chosen(); boolean read = false;
            for (Uri u : all) try (InputStream s = getContentResolver().openInputStream(u)) { if (s != null) { c2.add(s); read = true; } } catch (Exception e) { Log.w("GargoylesQuest", e); }
            if (!read && c2.rom == null && c2.patch == null && c2.done == null) { runOnUiThread(() -> Toast.makeText(this, "The file cannot be read", Toast.LENGTH_LONG).show()); return; }
            boolean dx = c2.patch != null || c2.done != null;
            if (c2.rom != null) hand(c2.rom, "chosen.gb"); else if (!dx) hand(c2.other, "chosen.gb");       /* the ROM first: the patch needs it; not the ROM: the program says so */
            if (c2.patch != null) hand(c2.patch, "chosen.ips"); if (c2.done != null) hand(c2.done, "chosen.gbc");
        }).start();
    }

    /** into the app's own folder, and on to the program as a dropped file */
    private void hand(byte[] b, String name) {
        File in = new File(getFilesDir(), "in"), f = new File(in, name); in.mkdirs();
        try (FileOutputStream o = new FileOutputStream(f)) { o.write(b); } catch (Exception e) { Log.w("GargoylesQuest", e); return; }
        SDLActivity.onNativeDropFile(f.getAbsolutePath());
    }

    /** The program's variables live as long as the process: the next start needs a new one. */
    @Override protected void onDestroy() { boolean end = isFinishing(); super.onDestroy(); if (end) System.exit(0); }
}
