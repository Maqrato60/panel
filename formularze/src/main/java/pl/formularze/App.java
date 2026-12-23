package pl.formularze;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.awt.Desktop;
import java.io.ByteArrayOutputStream;
import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.PrintStream;
import java.net.BindException;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.zip.GZIPOutputStream;

/** Serwer: podaje stronę i obsługuje jej zapytania. Formularz widzi każdy z linkiem, resztę tylko organizator. */
public final class App {
    private static final int MAX_BODY = 512 * 1024;
    private static final int MAX_ANSWERS = 64 * 1024;
    private static final int SUBMITS_PER_MINUTE = 60;
    private static final Map<String, String> MIME = Map.of(
            "html", "text/html; charset=utf-8", "css", "text/css; charset=utf-8", "js", "text/javascript; charset=utf-8",
            "woff2", "font/woff2", "wasm", "application/wasm", "json", "application/json; charset=utf-8", "svg", "image/svg+xml");

    private final Store store;
    private final String key;
    private final int port;
    private final String publicUrl;
    private final Map<String, AtomicInteger> submits = new ConcurrentHashMap<>();
    private volatile long minute;
    private HttpServer server;

    /** publicUrl: adres strony w internecie, gdy przed programem stoi serwer HTTPS (np. Caddy); pusty przy pracy na komputerze. */
    App(Store store, String key, String host, int port, String publicUrl) throws IOException {
        this.publicUrl = publicUrl;
        this.store = store;
        this.key = key;
        server = HttpServer.create(host.isEmpty() ? new InetSocketAddress(port) : new InetSocketAddress(host, port), 0);
        this.port = server.getAddress().getPort();
        server.createContext("/", this::handle);
        server.setExecutor(Executors.newFixedThreadPool(16));
        server.start();
    }

    int port() { return port; }

    void stop() { server.stop(0); }

    public static void main(String[] args) throws Exception {
        System.setProperty("sun.net.httpserver.maxReqTime", "20");
        System.setProperty("sun.net.httpserver.maxRspTime", "60");
        PrintStream out = new PrintStream(new FileOutputStream(FileDescriptor.out), true, StandardCharsets.UTF_8);
        Path data = Path.of(env("DANE", "dane"));
        Files.createDirectories(data);
        FileChannel lockFile = FileChannel.open(data.resolve("blokada"), StandardOpenOption.CREATE, StandardOpenOption.WRITE);
        if (lockFile.tryLock() == null) {
            out.println("Formularze już działają w innym oknie. Użyj tamtego okna albo najpierw je zamknij.");
            System.exit(1);
        }
        String version = version();
        try {
            Path copy = Backup.beforeUpdate(data, version);
            if (copy != null) out.println("Nowa wersja programu. Kopia danych sprzed aktualizacji: " + copy.toAbsolutePath());
        } catch (IOException e) {
            out.println("Nie udało się zrobić kopii danych przed aktualizacją: " + e.getMessage());
        }
        Store store = new Store(data, starter());
        String key = loadKey(data.resolve("klucz.txt"));

        int wanted;
        try {
            wanted = Integer.parseInt(env("PORT", "8080"));
        } catch (NumberFormatException e) {
            out.println("PORT musi być liczbą.");
            System.exit(1);
            return;
        }
        String host = env("HOST", "");
        String publicUrl = env("ADRES", "").replaceFirst("/+$", "");
        if (!publicUrl.isEmpty() && !publicUrl.matches("https?://[A-Za-z0-9.:-]+")) {
            out.println("ADRES musi wyglądać tak: https://formularze.example.com");
            System.exit(1);
        }
        // Za serwerem HTTPS port musi być dokładnie ten, na który on przekazuje ruch.
        int spare = publicUrl.isEmpty() ? 10 : 0;
        App app = null;
        for (int port = wanted; app == null; port++) {
            try {
                app = new App(store, key, host, port, publicUrl);
            } catch (BindException e) {
                if (port >= wanted + spare) {
                    out.println("Porty " + wanted + "-" + port + " są zajęte. Zamknij inny program albo ustaw zmienną PORT.");
                    System.exit(1);
                }
            }
        }

        if (!publicUrl.isEmpty()) {
            // Klucz nie trafia do dziennika systemowego.
            out.println("Formularze działają na porcie " + app.port() + ", adres: " + publicUrl);
            out.println("Klucz do panelu organizatora jest w pliku " + data.resolve("klucz.txt").toAbsolutePath());
            return;
        }

        String panel = "http://localhost:" + app.port() + "/wejscie?klucz=" + key;
        out.println();
        out.println("  Formularze działają.");
        out.println("  Panel organizatora (tylko dla Ciebie): " + panel);
        out.println("  Adres dla osób w tej samej sieci:      " + lanAddress(app.port()));
        out.println("  Aby zakończyć, zamknij to okno.");
        out.println();
        if (!List.of(args).contains("--bez-przegladarki")) openBrowser(panel);
    }

    private static String env(String name, String fallback) {
        String v = System.getenv(name);
        return v == null || v.isBlank() ? fallback : v;
    }

    static String version() throws IOException {
        try (InputStream in = App.class.getResourceAsStream("/wersja.txt")) {
            return new String(in.readAllBytes(), StandardCharsets.UTF_8).strip();
        }
    }

    private static Map<String, Object> starter() throws IOException {
        try (InputStream in = App.class.getResourceAsStream("/web/among-us.json")) {
            return Json.parseObject(new String(in.readAllBytes(), StandardCharsets.UTF_8));
        }
    }

    private static String loadKey(Path file) throws IOException {
        if (Files.exists(file)) {
            String saved = Files.readString(file).strip();
            if (saved.matches("[A-Za-z0-9]{16,}")) return saved;
        }
        String fresh = Store.randomId(28);
        Files.writeString(file, fresh);
        try {
            Files.setPosixFilePermissions(file, PosixFilePermissions.fromString("rw-------"));
        } catch (UnsupportedOperationException e) {
            // Windows: plik i tak leży w folderze użytkownika.
        }
        return fresh;
    }

    private static void openBrowser(String url) {
        try {
            if (Desktop.isDesktopSupported()) Desktop.getDesktop().browse(URI.create(url));
        } catch (Exception | LinkageError e) {
            // Bez pulpitu wystarczy adres wypisany w oknie.
        }
    }

    /** Adres karty sieciowej, której system używa do łączenia się z siecią. Nic nie jest wysyłane. */
    private static String lanAddress(int port) {
        try (DatagramSocket s = new DatagramSocket()) {
            s.connect(InetAddress.getByName("192.0.2.1"), 9);
            String ip = s.getLocalAddress().getHostAddress();
            if (!ip.equals("0.0.0.0")) return "http://" + ip + ":" + port;
        } catch (Exception e) {
            // Brak sieci.
        }
        return "http://localhost:" + port;
    }

    private void handle(HttpExchange x) throws IOException {
        try (x) {
            try {
                var h = x.getResponseHeaders();
                h.set("X-Content-Type-Options", "nosniff");
                h.set("Referrer-Policy", "no-referrer");
                h.set("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; "
                        + "style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");
                String path = x.getRequestURI().getPath();
                if (path.equals("/wejscie")) enter(x);
                else if (path.startsWith("/api/")) api(x, path.substring(5).split("/", -1));
                else file(x, path);
            } catch (Rules.Invalid e) {
                json(x, 400, Map.of("error", e.getMessage(), "fields", e.fields));
            } catch (Json.BadJson e) {
                json(x, 400, Map.of("error", "Serwer nie zrozumiał danych."));
            } catch (HttpError e) {
                json(x, e.status, Map.of("error", e.getMessage()));
            } catch (RuntimeException e) {
                e.printStackTrace();
                json(x, 500, Map.of("error", "Serwer nie zapisał danych. Sprawdź okno programu."));
            }
        }
    }

    private static final class HttpError extends RuntimeException {
        final int status;

        HttpError(int status, String message) {
            super(message);
            this.status = status;
        }
    }

    private void enter(HttpExchange x) throws IOException {
        String query = x.getRequestURI().getQuery();
        if (query != null && query.startsWith("klucz=") && isKey(query.substring(6))) setCookie(x);
        x.getResponseHeaders().set("Location", "/");
        x.sendResponseHeaders(302, -1);
    }

    private void setCookie(HttpExchange x) {
        x.getResponseHeaders().add("Set-Cookie", "klucz=" + key + "; Path=/; HttpOnly; SameSite=Lax; Max-Age=31536000"
                + (publicUrl.startsWith("https://") ? "; Secure" : ""));
    }

    private boolean isKey(String given) {
        return MessageDigest.isEqual(given.getBytes(StandardCharsets.UTF_8), key.getBytes(StandardCharsets.UTF_8));
    }

    private boolean isOwner(HttpExchange x) {
        for (String header : x.getRequestHeaders().getOrDefault("Cookie", List.of())) {
            for (String part : header.split(";")) {
                if (part.strip().startsWith("klucz=") && isKey(part.strip().substring(6))) return true;
            }
        }
        return false;
    }

    private void ownerOnly(HttpExchange x) {
        if (!isOwner(x)) throw new HttpError(401, "To może zrobić tylko organizator.");
    }

    private void api(HttpExchange x, String[] p) throws IOException {
        String route = x.getRequestMethod() + " " + p[0] + "/" + p.length;
        switch (route) {
            case "GET me/1" -> json(x, 200, isOwner(x) ? Map.of("owner", true, "version", version(), "lan", publicUrl.isEmpty() ? lanAddress(port) : publicUrl) : Map.of("owner", false));
            case "POST login/1" -> {
                limit(x, "login");
                if (!(body(x).get("key") instanceof String given) || !isKey(given.strip())) throw new HttpError(401, "Ten klucz nie pasuje.");
                setCookie(x);
                json(x, 200, Map.of("owner", true));
            }
            case "GET forms/1" -> { ownerOnly(x); json(x, 200, store.list()); }
            case "POST forms/1" -> { ownerOnly(x); json(x, 201, store.create(body(x))); }
            case "GET forms/2" -> json(x, 200, found(store.view(p[1], isOwner(x))));
            case "PUT forms/2" -> { ownerOnly(x); json(x, 200, found(store.update(p[1], body(x)))); }
            case "DELETE forms/2" -> { ownerOnly(x); done(x, store.delete(p[1])); }
            case "GET forms/3" -> { ownerOnly(x); responsesOnly(p); json(x, 200, found(store.responses(p[1]))); }
            case "POST forms/3" -> {
                // Bilet trudno zgadnąć (128 bitów), a kilka osób za jednym adresem może często odświeżać, więc tu nie ma limitu prób.
                if (p[2].equals("mine")) {
                    json(x, 200, found(store.mine(p[1], Rules.list(body(x, MAX_ANSWERS).get("tickets")))));
                    return;
                }
                boolean withdraw = p[2].equals("withdraw");
                boolean edit = p[2].equals("edit");
                if (!withdraw && !edit) responsesOnly(p);
                limit(x, p[2]);
                Map<String, Object> sent = body(x, MAX_ANSWERS);
                if (withdraw) {
                    done(x, store.withdraw(p[1], sent.get("ticket")));
                    return;
                }
                if (!(sent.get("answers") instanceof Map<?, ?> answers)) throw new HttpError(400, "Brakuje odpowiedzi.");
                done(x, edit ? store.edit(p[1], sent.get("ticket"), answers) : store.respond(p[1], answers, sent.get("ticket"), sent.get("password")));
            }
            case "DELETE forms/3" -> { ownerOnly(x); responsesOnly(p); done(x, store.clear(p[1])); }
            case "PUT forms/4" -> { ownerOnly(x); responsesOnly(p); done(x, store.mark(p[1], p[3], body(x))); }
            case "DELETE forms/4" -> { ownerOnly(x); responsesOnly(p); done(x, store.deleteResponse(p[1], p[3])); }
            default -> throw new HttpError(404, "Nie ma takiego adresu.");
        }
    }

    private static void responsesOnly(String[] p) {
        if (!p[2].equals("responses")) throw new HttpError(404, "Nie ma takiego adresu.");
    }

    private static <T> T found(T value) {
        if (value == null) throw new HttpError(404, "Nie ma takiego formularza.");
        return value;
    }

    private static void done(HttpExchange x, boolean ok) throws IOException {
        if (!ok) throw new HttpError(404, "Nie ma takiego formularza.");
        json(x, 200, Map.of("ok", true));
    }

    /** Za serwerem HTTPS każde połączenie przychodzi z tego samego komputera, a adres gościa dopisuje on na końcu nagłówka. */
    private String client(HttpExchange x) {
        InetAddress peer = x.getRemoteAddress().getAddress();
        String forwarded = x.getRequestHeaders().getFirst("X-Forwarded-For");
        if (publicUrl.isEmpty() || !peer.isLoopbackAddress() || forwarded == null) return peer.getHostAddress();
        return forwarded.substring(forwarded.lastIndexOf(',') + 1).strip();
    }

    private void limit(HttpExchange x, String what) {
        long now = System.currentTimeMillis() / 60_000;
        synchronized (submits) {
            if (now != minute) {
                minute = now;
                submits.clear();
            }
        }
        String who = what + client(x);
        if (submits.computeIfAbsent(who, k -> new AtomicInteger()).incrementAndGet() > SUBMITS_PER_MINUTE) {
            throw new HttpError(429, "Za dużo prób naraz. Poczekaj minutę i spróbuj ponownie.");
        }
    }

    private static Map<String, Object> body(HttpExchange x) throws IOException {
        return body(x, MAX_BODY);
    }

    private static Map<String, Object> body(HttpExchange x, int max) throws IOException {
        // Wymóg JSON-a sprawia, że obca strona nie wyśle tu zwykłego formularza HTML.
        String type = x.getRequestHeaders().getFirst("Content-Type");
        if (type == null || !type.startsWith("application/json")) throw new HttpError(415, "Oczekiwano danych JSON.");
        byte[] bytes = x.getRequestBody().readNBytes(max + 1);
        if (bytes.length > max) {
            // Doczytanie reszty pozwala przeglądarce odebrać komunikat zamiast zerwanego połączenia.
            x.getRequestBody().readNBytes(8 * MAX_BODY);
            throw new HttpError(413, "Dane są za duże.");
        }
        return Json.parseObject(new String(bytes, StandardCharsets.UTF_8));
    }

    private static void json(HttpExchange x, int status, Object value) throws IOException {
        x.getResponseHeaders().set("Cache-Control", "no-store");
        send(x, status, "application/json; charset=utf-8", Json.write(value).getBytes(StandardCharsets.UTF_8));
    }

    private static void file(HttpExchange x, String path) throws IOException {
        if (path.equals("/")) path = "/index.html";
        String type = MIME.get(path.substring(path.lastIndexOf('.') + 1));
        if (type == null || !path.matches("(/[a-z0-9-]+)+\\.[a-z0-9]+")) throw new HttpError(404, "Nie ma takiej strony.");
        Asset asset = ASSETS.get(path);
        if (asset == null) {
            try (InputStream in = App.class.getResourceAsStream("/web" + path)) {
                if (in == null) throw new HttpError(404, "Nie ma takiej strony.");
                asset = Asset.of(in.readAllBytes(), type);
            }
            ASSETS.put(path, asset);
        }
        var h = x.getResponseHeaders();
        // Przeglądarka pyta przy każdym wejściu, więc aktualizację widać od razu, ale bez zmian dostaje tylko krótkie „304”.
        h.set("Cache-Control", path.endsWith(".woff2") ? "max-age=31536000" : "no-cache");
        h.set("ETag", asset.tag);
        h.set("Vary", "Accept-Encoding");
        String known = x.getRequestHeaders().getFirst("If-None-Match");
        if (known != null && known.contains(asset.tag)) {
            x.sendResponseHeaders(304, -1);
            return;
        }
        String accepts = x.getRequestHeaders().getFirst("Accept-Encoding");
        boolean packed = asset.packed != null && accepts != null && accepts.matches("(?i).*\\bgzip\\b(?!\\s*;\\s*q=0(\\.0*)?\\s*(,|$)).*");
        if (packed) h.set("Content-Encoding", "gzip");
        send(x, 200, type, packed ? asset.packed : asset.plain);
    }

    /** Pliki strony są wbudowane w program, więc wystarczy raz je wczytać i skompresować. */
    private static final Map<String, Asset> ASSETS = new ConcurrentHashMap<>();

    private record Asset(byte[] plain, byte[] packed, String tag) {
        static Asset of(byte[] plain, String type) throws IOException {
            byte[] packed = null;
            if (!type.startsWith("font/")) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                try (GZIPOutputStream gzip = new GZIPOutputStream(out)) { gzip.write(plain); }
                packed = out.toByteArray();
            }
            try {
                byte[] hash = MessageDigest.getInstance("SHA-256").digest(plain);
                return new Asset(plain, packed, "W/\"" + HexFormat.of().formatHex(hash, 0, 12) + "\"");
            } catch (NoSuchAlgorithmException e) {
                throw new IllegalStateException(e);
            }
        }
    }

    private static void send(HttpExchange x, int status, String type, byte[] bytes) throws IOException {
        x.getResponseHeaders().set("Content-Type", type);
        boolean head = x.getRequestMethod().equals("HEAD");
        x.sendResponseHeaders(status, head || bytes.length == 0 ? -1 : bytes.length);
        if (!head) x.getResponseBody().write(bytes);
    }
}
