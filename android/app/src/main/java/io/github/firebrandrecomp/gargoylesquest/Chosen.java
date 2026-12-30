package io.github.firebrandrecomp.gargoylesquest;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** What the player chose: the ROM, as it is or inside a zip, known by its contents and never by its name.
 *  Built with Claude, from Anthropic, under the maintainer's supervision. MIT. */
final class Chosen {
    static final long ROM_CRC = 0x0030E61FL; static final int ROM_SIZE = 131072;
    private static final int LIMIT = 1 << 20, ENTRIES = 5000;
    byte[] rom, other;         /* other: something else, so that the program can say what it needs */

    void add(InputStream in) throws IOException {
        BufferedInputStream b = new BufferedInputStream(in, 65536); b.mark(8); int p = b.read(), k = b.read(), c = b.read(), d = b.read(); b.reset();
        if (p != 'P' || k != 'K' || !(c == 3 && d == 4 || c == 5 && d == 6)) { sort(read(b)); return; }
        ZipInputStream z = new ZipInputStream(b); ZipEntry e; int n = 0;
        while ((e = z.getNextEntry()) != null && n++ < ENTRIES && rom == null) if (!e.isDirectory()) sort(read(z));
        if (rom == null && other == null) other = new byte[0];
    }

    private void sort(byte[] b) {
        CRC32 c = new CRC32(); c.update(b);
        if (b.length == ROM_SIZE && c.getValue() == ROM_CRC) rom = b;
        else if (other == null) other = b;
    }

    /** at most LIMIT bytes: larger files are not it, and a zip in a zip or a bomb does no harm */
    private static byte[] read(InputStream s) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[65536]; int n;
        while (o.size() <= LIMIT && (n = s.read(b)) > 0) o.write(b, 0, n);
        return o.toByteArray();
    }
}
