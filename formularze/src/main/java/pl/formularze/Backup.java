package pl.formularze;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Stream;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/** Kopia formularzy i odpowiedzi robiona sama przy pierwszym starcie nowej wersji. Klucza organizatora w niej nie ma. */
final class Backup {
    private static final int KEEP = 5;

    private Backup() { }

    /** Zwraca plik z kopią albo null, gdy wersja się nie zmieniła lub nie ma jeszcze danych. */
    static Path beforeUpdate(Path data, String version) throws IOException {
        Path mark = data.resolve("wersja.txt");
        if (Files.exists(mark) && Files.readString(mark).strip().equals(version)) return null;
        Path copy = null;
        if (Files.isDirectory(data.resolve("formularze"))) {
            Path folder = data.resolve("kopie");
            Files.createDirectories(folder);
            copy = folder.resolve(LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd_HH-mm-ss")) + ".zip");
            Path part = folder.resolve("kopia.tmp");
            try {
                requireSpace(data, folder);
                write(data, part);
                Files.move(part, copy, StandardCopyOption.REPLACE_EXISTING);
            } catch (IOException e) {
                Files.deleteIfExists(part); // resztka kopii nie może zabierać miejsca nowym odpowiedziom
                throw e;
            }
            removeOld(folder);
        }
        Files.writeString(mark, version);
        return copy;
    }

    /** Kopia nie może zająć więcej niż połowy wolnego miejsca. Zip jest mniejszy od danych, więc to ostrożny szacunek. */
    private static void requireSpace(Path data, Path folder) throws IOException {
        long size = 0;
        for (String name : List.of("formularze", "odpowiedzi")) {
            if (!Files.isDirectory(data.resolve(name))) continue;
            for (Path file : files(data.resolve(name))) size += Files.size(file);
        }
        if (size > Files.getFileStore(folder).getUsableSpace() / 2) throw new IOException("za mało wolnego miejsca na dysku");
    }

    private static void write(Path data, Path target) throws IOException {
        Files.deleteIfExists(target);
        Files.createFile(target);
        try {
            Files.setPosixFilePermissions(target, PosixFilePermissions.fromString("rw-------"));
        } catch (UnsupportedOperationException e) {
            // Windows: plik i tak leży w folderze użytkownika.
        }
        try (ZipOutputStream zip = new ZipOutputStream(Files.newOutputStream(target))) {
            for (String name : List.of("formularze", "odpowiedzi")) {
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

    private static void removeOld(Path folder) throws IOException {
        List<Path> copies = files(folder).stream().filter(p -> p.getFileName().toString().matches("\\d{4}-.*\\.zip"))
                .sorted(Comparator.comparing((Path p) -> p.getFileName().toString()).reversed()).toList();
        for (Path old : copies.subList(Math.min(KEEP, copies.size()), copies.size())) Files.delete(old);
    }

    private static List<Path> files(Path folder) throws IOException {
        try (Stream<Path> s = Files.list(folder)) {
            return s.filter(Files::isRegularFile).toList();
        }
    }
}
