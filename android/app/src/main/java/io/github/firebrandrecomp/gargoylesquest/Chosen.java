package io.github.firebrandrecomp.gargoylesquest;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** What the player chose: the ROM and the DX files, as they are or inside a zip, known by their contents and never by their names.
 *  Built with Claude, from Anthropic, under the maintainer's supervision. MIT. */
final class Chosen {
    static final long ROM_CRC = 0x0030E61FL; static final int ROM_SIZE = 131072, DX_SIZE = 262144;
    private static final int LIMIT = 1 << 20, ENTRIES = 5000;
    byte[] rom, patch, done, other;         /* other: something else, so that the program can say what it needs */

    void add(InputStream in) throws IOException {
        BufferedInputStream b = new BufferedInputStream(in, 65536); b.mark(8); int p = b.read(), k = b.read(), c = b.read(), d = b.read(); b.reset();
        if (p != 'P' || k != 'K' || !(c == 3 && d == 4 || c == 5 && d == 6)) { sort(read(b)); return; }
        ZipInputStream z = new ZipInputStream(b); ZipEntry e; int n = 0;
        while ((e = z.getNextEntry()) != null && n++ < ENTRIES && !(rom != null && (patch != null || done != null))) if (!e.isDirectory()) sort(read(z));
        if (rom == null && patch == null && done == null && other == null) other = new byte[0];
    }

    private void sort(byte[] b) {
        CRC32 c = new CRC32(); c.update(b);
        if (b.length == ROM_SIZE && c.getValue() == ROM_CRC) rom = b;
        else if (b.length > 5 && b[0] == 'P' && b[1] == 'A' && b[2] == 'T' && b[3] == 'C' && b[4] == 'H') { if (patch == null) patch = b; }
        else if (b.length == DX_SIZE) { if (done == null) done = b; }
        else if (other == null) other = b;
    }

    /** at most LIMIT bytes: larger files are none of these, and a zip in a zip or a bomb does no harm */
    private static byte[] read(InputStream s) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[65536]; int n;
        while (o.size() <= LIMIT && (n = s.read(b)) > 0) o.write(b, 0, n);
        return o.toByteArray();
    }
}
