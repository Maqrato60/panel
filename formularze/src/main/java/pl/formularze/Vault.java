package pl.formularze;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.file.attribute.PosixFilePermissions;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.HexFormat;
import java.util.List;
import java.util.stream.Stream;
import javax.crypto.Cipher;
import javax.crypto.CipherInputStream;
import javax.crypto.CipherOutputStream;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * Sejf: szyfruje pliki z danymi (AES-256-GCM). Zmiana choćby jednego znaku w pliku albo przeniesienie go pod inny
 * formularz sprawia, że odczyt się nie uda, więc podmienione dane nie przejdą niezauważone.
 */
final class Vault {
    private static final String MARK = "S1:";
    private static final String CHECK = "sejf";
    /** Treść znacznika, gdy wszystkie stare pliki są już zaszyfrowane. */
    private static final String FINISHED = "komplet";
    private static final SecureRandom RANDOM = new SecureRandom();

    private final byte[] key;
    /** Czy klucz leży poza folderem z danymi. Wtedy sama kopia tego folderu nic nikomu nie da. */
    final boolean separate;
    private boolean finished;

    private Vault(byte[] key, boolean separate) {
        this.key = key;
        this.separate = separate;
    }

    static final class Broken extends RuntimeException {
        Broken(String message) { super(message); }
    }

    /**
     * outside: plik z kluczem spoza folderu danych albo null. Gdy dane są już zaszyfrowane, a żaden klucz nie pasuje, program
     * nie może ruszyć: z pustą listą formularzy wyglądałby na działający, a następny zapis mógłby coś nadpisać.
     */
    static Vault open(Path data, Path outside) throws IOException {
        Path inside = data.resolve("sejf.klucz");
        Path check = data.resolve("sejf.txt");
        List<Vault> keys = new ArrayList<>();
        if (outside != null && Files.exists(outside)) keys.add(new Vault(readKey(outside), true));
        if (Files.exists(inside)) keys.add(new Vault(readKey(inside), false));

        String[] known = sample(data, check);
        if (known != null) {
            for (Vault v : keys) {
                try {
                    String text = v.open(known[0], known[1]);
                    v.finished = !Files.exists(check) || text.equals(FINISHED);
                    if (!Files.exists(check)) v.finish(data);
                    return v;
                } catch (Broken e) {
                    // Może pasuje następny klucz.
                }
            }
            throw new IOException("Dane są zaszyfrowane, ale " + (keys.isEmpty() ? "brakuje pliku sejf.klucz." : "plik sejf.klucz do nich nie pasuje.")
                    + " Przywróć właściwy plik. Danych nikt nie zmienił.");
        }
        if (keys.isEmpty()) {
            byte[] fresh = new byte[32];
            RANDOM.nextBytes(fresh);
            writePrivate(inside, HexFormat.of().formatHex(fresh));
            // Zaraz potem znikną jawne pliki, więc klucz musi być na pewno na dysku.
            if (!Arrays.equals(fresh, readKey(inside))) throw new IOException("Nie udało się zapisać klucza szyfrującego.");
            keys.add(new Vault(fresh, false));
        }
        Vault chosen = keys.get(0);
        writePrivate(check, chosen.seal(CHECK, CHECK));
        return chosen;
    }

    /** Dowolny zaszyfrowany tekst z folderu danych i jego kontekst, do sprawdzenia klucza. Null, gdy nic nie jest zaszyfrowane. */
    private static String[] sample(Path data, Path check) throws IOException {
        if (Files.exists(check)) return new String[] {Files.readString(check).strip(), CHECK};
        Path account = data.resolve("konto.json");
        if (Files.exists(account)) return new String[] {Files.readString(account), "konto"};
        if (!Files.isDirectory(data.resolve("formularze"))) return null;
        try (Stream<Path> files = Files.list(data.resolve("formularze"))) {
            for (Path file : files.filter(p -> p.toString().endsWith(".json")).toList()) {
                String text = new String(Files.readAllBytes(file), StandardCharsets.UTF_8);
                if (isSealed(text)) return new String[] {text, "formularz:" + file.getFileName().toString().replaceFirst("\\.json$", "")};
            }
        }
        return null;
    }

    private static byte[] readKey(Path file) throws IOException {
        String text = Files.readString(file).strip();
        if (!text.matches("[0-9a-fA-F]{64}")) throw new IOException("Plik " + file + " jest uszkodzony. Powinien mieć 64 znaki 0-9 i a-f.");
        return HexFormat.of().parseHex(text);
    }

    /** Odkąd wszystko jest zaszyfrowane, jawny plik w folderze danych musiał podłożyć ktoś spoza programu. */
    boolean allSealed() { return finished; }

    void finish(Path data) throws IOException {
        writePrivate(data.resolve("sejf.txt"), seal(FINISHED, CHECK));
        finished = true;
    }

    static boolean isSealed(String text) { return text.startsWith(MARK); }

    /** Klucz do przechowania w bezpiecznym miejscu, na wypadek utraty pliku. */
    String recoveryKey() { return HexFormat.of().formatHex(key); }

    /** context wiąże szyfrogram z miejscem, w którym leży, np. „odpowiedzi:among-us”. */
    String seal(String text, String context) {
        try {
            byte[] nonce = nonce();
            byte[] hidden = cipher(Cipher.ENCRYPT_MODE, nonce, context).doFinal(text.getBytes(StandardCharsets.UTF_8));
            byte[] all = Arrays.copyOf(nonce, nonce.length + hidden.length);
            System.arraycopy(hidden, 0, all, nonce.length, hidden.length);
            return MARK + Base64.getEncoder().encodeToString(all);
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    String open(String sealed, String context) {
        try {
            if (!isSealed(sealed)) throw new Broken("dane nie są zaszyfrowane");
            byte[] all = Base64.getDecoder().decode(sealed.substring(MARK.length()).strip());
            if (all.length < 28) throw new Broken("dane są ucięte");
            return new String(cipher(Cipher.DECRYPT_MODE, Arrays.copyOf(all, 12), context).doFinal(all, 12, all.length - 12), StandardCharsets.UTF_8);
        } catch (GeneralSecurityException | IllegalArgumentException e) {
            throw new Broken("dane zmienione poza programem albo zaszyfrowane innym kluczem");
        }
    }

    OutputStream sealing(OutputStream out, String context) throws IOException {
        try {
            byte[] nonce = nonce();
            out.write(nonce);
            return new CipherOutputStream(out, cipher(Cipher.ENCRYPT_MODE, nonce, context));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    InputStream opening(InputStream in, String context) throws IOException {
        try {
            return new CipherInputStream(in, cipher(Cipher.DECRYPT_MODE, in.readNBytes(12), context));
        } catch (GeneralSecurityException e) {
            throw new IOException("Uszkodzony plik.", e);
        }
    }

    private static byte[] nonce() {
        byte[] nonce = new byte[12];
        RANDOM.nextBytes(nonce);
        return nonce;
    }

    private Cipher cipher(int mode, byte[] nonce, String context) throws GeneralSecurityException {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(mode, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, nonce));
        c.updateAAD(context.getBytes(StandardCharsets.UTF_8));
        return c;
    }

    /**
     * Zapisuje plik czytelny tylko dla właściciela: najpierw tymczasowy, na pewno na dysku, potem podmiana. Dzięki temu przerwany
     * zapis ani brak prądu nie zostawi pustego albo uciętego pliku.
     */
    static void writePrivate(Path file, String text) throws IOException {
        Path tmp = file.resolveSibling(file.getFileName() + ".tmp");
        createPrivate(tmp);
        try (FileChannel out = FileChannel.open(tmp, StandardOpenOption.WRITE, StandardOpenOption.TRUNCATE_EXISTING)) {
            ByteBuffer bytes = ByteBuffer.wrap(text.getBytes(StandardCharsets.UTF_8));
            while (bytes.hasRemaining()) out.write(bytes);
            out.force(true);
        }
        try {
            Files.move(tmp, file, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
        } catch (AtomicMoveNotSupportedException e) {
            Files.move(tmp, file, StandardCopyOption.REPLACE_EXISTING);
        }
        try (FileChannel folder = FileChannel.open(file.toAbsolutePath().getParent(), StandardOpenOption.READ)) {
            folder.force(true);
        } catch (IOException e) {
            // Windows nie pozwala otworzyć folderu i nie potrzebuje tego kroku.
        }
    }

    static void createPrivate(Path file) throws IOException {
        if (!Files.exists(file)) Files.createFile(file);
        try {
            Files.setPosixFilePermissions(file, PosixFilePermissions.fromString("rw-------"));
        } catch (UnsupportedOperationException e) {
            // Windows: plik i tak leży w folderze użytkownika.
        }
    }
}
