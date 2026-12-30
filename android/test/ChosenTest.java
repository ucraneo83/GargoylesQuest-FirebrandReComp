package io.github.firebrandrecomp.gargoylesquest;
import java.io.*; import java.nio.file.*; import java.util.*; import java.util.zip.*;
/** Without Android: java ... ChosenTest ROM DX.ips DX.gbc (see android/test/run.sh) */
public class ChosenTest {
    static int bad; static void ok(String t, boolean c) { System.out.println((c ? "ok    " : "FAIL  ") + t); if (!c) bad++; }
    static byte[] zip(Object... a) throws IOException { ByteArrayOutputStream o = new ByteArrayOutputStream(); try (ZipOutputStream z = new ZipOutputStream(o)) { for (int i = 0; i < a.length; i += 2) { z.putNextEntry(new ZipEntry((String) a[i])); if (a[i + 1] != null) z.write((byte[]) a[i + 1]); z.closeEntry(); } } return o.toByteArray(); }
    static Chosen get(byte[]... a) throws IOException { Chosen c = new Chosen(); for (byte[] b : a) c.add(new ByteArrayInputStream(b)); return c; }
    public static void main(String[] v) throws Exception {
        byte[] rom = Files.readAllBytes(Paths.get(v[0])), ips = Files.readAllBytes(Paths.get(v[1])), gbc = Files.readAllBytes(Paths.get(v[2])), text = "read me".getBytes(), big = new byte[5 << 20], wrong = rom.clone(); wrong[777] ^= 1;
        Chosen c = get(rom); ok("the ROM as it is", Arrays.equals(c.rom, rom) && c.other == null);
        c = get(rom, ips); ok("the ROM and the patch", Arrays.equals(c.rom, rom) && Arrays.equals(c.patch, ips));
        c = get(zip("readme.txt", text, "sub/", null, "sub/some name.bin", rom)); ok("in a zip, in a folder, under any name", Arrays.equals(c.rom, rom));
        c = get(zip("a.ips", ips, "big.iso", big, "other.gb", wrong, "game.gb", rom)); ok("ROM and patch in one zip, beside other files", Arrays.equals(c.rom, rom) && Arrays.equals(c.patch, ips));
        c = get(zip("dx.gbc", gbc)); ok("the finished DX file in a zip", Arrays.equals(c.done, gbc) && c.rom == null);
        c = get(zip("other.gb", wrong)); ok("another ROM in a zip is not taken, but handed on to be named", c.rom == null && Arrays.equals(c.other, wrong));
        c = get(zip()); ok("an empty zip", c.rom == null && c.other != null);
        c = get(wrong); ok("another ROM", c.rom == null && c.other != null);
        c = get(big); ok("a large file is not read whole", c.rom == null && c.other.length < 2 << 20);
        boolean threw = false; try { c = get(Arrays.copyOf(zip("game.gb", rom), 3000)); } catch (IOException e) { threw = true; } ok("a cut zip does no harm", threw || c.rom == null);
        System.out.println(bad == 0 ? "OK" : "NOT OK"); System.exit(bad == 0 ? 0 : 1);
    }
}
