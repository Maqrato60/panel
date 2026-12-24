package pl.formularze;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

/** Zaszyfrowana kopia formularzy i odpowiedzi, robiona sama przy pierwszym starcie nowej wersji, i odszyfrowanie danych na żądanie. */
final class Backup {
    private static final int KEEP = 5;
    private static final String COPY = "kopia";
    private static final List<String> FOLDERS = List.of("formularze", "odpowiedzi");

    private Backup() { }

    /** Zwraca plik z kopią albo null, gdy wersja się nie zmieniła lub nie ma jeszcze danych. */
    static Path beforeUpdate(Path data, Vault vault, String version) throws IOException {
        Path mark = data.resolve("wersja.txt");
        if (Files.isDirectory(data.resolve("kopie"))) sealOldCopies(data.resolve("kopie"), vault);
        if (Files.exists(mark) && Files.readString(mark).strip().equals(version)) return null;
        Path copy = null;
        if (Files.isDirectory(data.resolve("formularze"))) {
            Path folder = data.resolve("kopie");
            Files.createDirectories(folder);
            copy = newCopy(folder);
            save(data, vault, folder, copy);
            removeOld(folder);
        }
        Vault.writePrivate(mark, version);
        return copy;
    }

    private static Path newCopy(Path folder) {
        return folder.resolve(LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd_HH-mm-ss")) + ".zip.sejf");
    }

    private static void save(Path data, Vault vault, Path folder, Path copy) throws IOException {
        Path part = folder.resolve("kopia.tmp");
        try {
            requireSpace(data, folder);
            write(data, part, vault);
            Files.move(part, copy, StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException e) {
            Files.deleteIfExists(part); // resztka kopii nie może zabierać miejsca nowym odpowiedziom
            throw e;
        }
    }

    /** Czy zostały jawne kopie z wersji 8, których nie udało się zaszyfrować. */
    static boolean hasPlainCopies(Path data) {
        try {
            return Files.isDirectory(data.resolve("kopie")) && files(data.resolve("kopie")).stream().anyMatch(p -> p.toString().endsWith(".zip"));
        } catch (IOException e) {
            return true;
        }
    }

    /**
     * Zastępuje formularze i odpowiedzi danymi z folderu zapisanego przez reveal() albo ze zwykłej kopii folderu z danymi.
     * Najpierw sprawdza wszystkie pliki, potem robi kopię obecnych i dopiero wtedy podmienia. Zwraca liczbę plików.
     */
    static int restore(Path data, Vault vault, Path source) throws IOException {
        if (!Files.isDirectory(source.resolve("formularze"))) throw new IOException("W folderze " + source + " nie ma podfolderu formularze.");
        Map<String, String> ready = new LinkedHashMap<>();
        for (String name : FOLDERS) {
            if (!Files.isDirectory(source.resolve(name))) continue;
            for (Path file : files(source.resolve(name))) {
                String plain = file.getFileName().toString();
                if (!plain.matches("[a-z0-9-]+\\.jsonl?")) continue;
                String context = context(name, plain);
                String text = Files.readString(file);
                StringBuilder out = new StringBuilder();
                try {
                    for (String part : name.equals("formularze") ? List.of(text.strip()) : List.of(text.split("\n"))) {
                        if (part.isBlank() && name.equals("odpowiedzi")) continue;
                        String clear = Vault.isSealed(part) ? vault.open(part, context) : part;
                        Json.parseObject(clear);
                        out.append(vault.seal(clear, context)).append('\n');
                    }
                } catch (Json.BadJson | Vault.Broken e) {
                    throw new IOException("Nie przywrócono niczego, bo plik " + file + " jest uszkodzony albo zaszyfrowany innym kluczem.");
                }
                ready.put(name + "/" + plain, out.toString());
            }
        }
        if (Files.isDirectory(data.resolve("formularze"))) {
            Files.createDirectories(data.resolve("kopie"));
            save(data, vault, data.resolve("kopie"), newCopy(data.resolve("kopie")));
        }
        for (String name : FOLDERS) {
            clear(data.resolve(name + ".nowe"));
            Files.createDirectories(data.resolve(name + ".nowe"));
        }
        for (var e : ready.entrySet()) Vault.writePrivate(data.resolve(e.getKey().replace("/", ".nowe/")), e.getValue());
        for (String name : FOLDERS) {
            clear(data.resolve(name + ".stare"));
            if (Files.exists(data.resolve(name))) Files.move(data.resolve(name), data.resolve(name + ".stare"));
            Files.move(data.resolve(name + ".nowe"), data.resolve(name));
            clear(data.resolve(name + ".stare"));
        }
        // Na serwerze robi to root, a pliki musi czytać użytkownik usługi.
        try (Stream<Path> all = Files.walk(data)) {
            for (Path p : all.toList()) if (!Files.getOwner(p).equals(Files.getOwner(data))) Files.setOwner(p, Files.getOwner(data));
        } catch (UnsupportedOperationException e) {
            // System bez właścicieli plików.
        }
        return ready.size();
    }

    private static void clear(Path folder) throws IOException {
        if (!Files.exists(folder)) return;
        for (Path file : files(folder)) Files.delete(file);
        Files.delete(folder);
    }

    private static String context(String folder, String name) {
        return (folder.equals("formularze") ? "formularz:" : "odpowiedzi:") + name.substring(0, name.lastIndexOf('.'));
    }

    /** Kopia nie może zająć więcej niż połowy wolnego miejsca. Zip jest mniejszy od danych, więc to ostrożny szacunek. */
    private static void requireSpace(Path data, Path folder) throws IOException {
        long size = 0;
        for (String name : FOLDERS) {
            if (!Files.isDirectory(data.resolve(name))) continue;
            for (Path file : files(data.resolve(name))) size += Files.size(file);
        }
        if (size > Files.getFileStore(folder).getUsableSpace() / 2) throw new IOException("za mało wolnego miejsca na dysku");
    }

    private static void write(Path data, Path target, Vault vault) throws IOException {
        Files.deleteIfExists(target);
        Vault.createPrivate(target);
        try (ZipOutputStream zip = new ZipOutputStream(vault.sealing(Files.newOutputStream(target), COPY))) {
            for (String name : FOLDERS) {
                Path folder = data.resolve(name);
                if (!Files.isDirectory(folder)) continue;
                for (Path file : files(folder)) {
                    zip.putNextEntry(new ZipEntry(name + "/" + file.getFileName()));
                    Files.copy(file, zip);
                    zip.closeEntry();
                }
            }
        }
    }

    /** Kopie z wersji 8 nie były szyfrowane. */
    private static void sealOldCopies(Path folder, Vault vault) throws IOException {
        for (Path old : files(folder)) {
            String name = old.getFileName().toString();
            if (!name.matches("\\d{4}-.*\\.zip")) continue;
            Path part = folder.resolve("kopia.tmp");
            try {
                Vault.createPrivate(part);
                try (var out = vault.sealing(Files.newOutputStream(part), COPY)) { Files.copy(old, out); }
                Files.move(part, folder.resolve(name + ".sejf"), StandardCopyOption.REPLACE_EXISTING);
                Files.delete(old);
            } catch (IOException e) {
                // Jedna nieczytelna kopia nie może wstrzymać reszty.
                Files.deleteIfExists(part);
                System.err.println("Nie udało się zaszyfrować starej kopii " + old + ": " + e.getMessage());
            }
        }
    }

    /** Zapisuje w pustym folderze czytelną wersję wszystkich danych i kopii. Oryginałów nie zmienia. Zwraca liczbę plików, których nie dało się otworzyć. */
    static int reveal(Path data, Vault vault, Path target) throws IOException {
        Files.createDirectories(target);
        try (Stream<Path> there = Files.list(target)) {
            if (there.findAny().isPresent()) throw new IOException("Folder " + target + " nie jest pusty. Podaj nowy.");
        }
        int bad = 0;
        for (String name : FOLDERS) {
            if (!Files.isDirectory(data.resolve(name))) continue;
            for (Path file : files(data.resolve(name))) bad += revealFile(name, file.getFileName().toString(), Files.readAllBytes(file), vault, target);
        }
        if (Files.isDirectory(data.resolve("uszkodzone"))) {
            Files.createDirectories(target.resolve("uszkodzone"));
            for (Path file : files(data.resolve("uszkodzone"))) {
                Path plain = target.resolve("uszkodzone").resolve(file.getFileName().toString().replace(".sejf", ""));
                try (InputStream in = Files.newInputStream(file); InputStream open = vault.opening(in, "uszkodzone")) {
                    Files.copy(open, plain, StandardCopyOption.REPLACE_EXISTING);
                } catch (IOException e) {
                    Files.deleteIfExists(plain);
                    System.err.println("Nie da się otworzyć pliku " + file);
                    bad++;
                }
            }
        }
        if (!Files.isDirectory(data.resolve("kopie"))) return bad;
        for (Path copy : files(data.resolve("kopie"))) {
            String name = copy.getFileName().toString();
            if (!name.endsWith(".zip.sejf")) continue;
            Path folder = target.resolve("kopie").resolve(name.replace(".zip.sejf", ""));
            try (InputStream in = Files.newInputStream(copy); ZipInputStream zip = new ZipInputStream(vault.opening(in, COPY))) {
                for (ZipEntry e; (e = zip.getNextEntry()) != null; ) {
                    String[] path = e.getName().split("/");
                    if (path.length == 2) bad += revealFile(path[0], path[1], zip.readAllBytes(), vault, folder);
                }
            } catch (IOException e) {
                System.err.println("Nie da się otworzyć kopii " + copy);
                bad++;
            }
        }
        return bad;
    }

    /** Zwraca 1, gdy czegoś w pliku nie dało się odczytać. */
    private static int revealFile(String folder, String name, byte[] content, Vault vault, Path target) throws IOException {
        if (!folder.matches("formularze|odpowiedzi") || !name.matches("[a-z0-9-]+\\.jsonl?")) return 0;
        String context = context(folder, name);
        StringBuilder out = new StringBuilder();
        int bad = 0;
        for (String line : new String(content, StandardCharsets.UTF_8).split("\n")) {
            try {
                out.append(Vault.isSealed(line) ? vault.open(line, context) : line).append('\n');
            } catch (Vault.Broken e) {
                bad = 1;
            }
        }
        if (bad > 0) System.err.println("Nieczytelne wpisy w pliku " + folder + "/" + name);
        if (bad > 0 && folder.equals("formularze")) return bad;
        Files.createDirectories(target.resolve(folder));
        Vault.writePrivate(target.resolve(folder).resolve(name), out.toString());
        return bad;
    }

    private static void removeOld(Path folder) throws IOException {
        List<Path> copies = files(folder).stream().filter(p -> p.getFileName().toString().matches("\\d{4}-.*\\.zip\\.sejf"))
                .sorted(Comparator.comparing((Path p) -> p.getFileName().toString()).reversed()).toList();
        for (Path old : copies.subList(Math.min(KEEP, copies.size()), copies.size())) Files.delete(old);
    }

    private static List<Path> files(Path folder) throws IOException {
        try (Stream<Path> s = Files.list(folder)) {
            return s.filter(Files::isRegularFile).toList();
        }
    }
}
