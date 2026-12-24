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
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.LinkedHashMap;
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
    private static final int WRONG_PASSWORDS_PER_MINUTE = 10;
    private static final Map<String, String> MIME = Map.of(
            "html", "text/html; charset=utf-8", "css", "text/css; charset=utf-8", "js", "text/javascript; charset=utf-8",
            "woff2", "font/woff2", "wasm", "application/wasm", "json", "application/json; charset=utf-8", "svg", "image/svg+xml");

    private final Store store;
    private final Auth auth;
    private final Passkeys passkeys;
    private final int port;
    private final String publicUrl;
    private final Map<String, AtomicInteger> submits = new ConcurrentHashMap<>();
    private volatile long minute;
    private HttpServer server;

    /** publicUrl: adres strony w internecie, gdy przed programem stoi serwer HTTPS (np. Caddy); pusty przy pracy na komputerze. */
    App(Store store, Auth auth, String host, int port, String publicUrl) throws IOException {
        this.publicUrl = publicUrl;
        this.store = store;
        this.auth = auth;
        server = HttpServer.create(host.isEmpty() ? new InetSocketAddress(port) : new InetSocketAddress(host, port), 0);
        this.port = server.getAddress().getPort();
        passkeys = new Passkeys(publicUrl.isEmpty() ? "http://localhost:" + port : publicUrl);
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
        if (List.of(args).contains("--odzyskaj")) {
            recover(out, data);
            return;
        }
        if (args.length > 0 && args[0].equals("--odszyfruj")) {
            if (args.length < 2) throw new IllegalArgumentException("Podaj folder, do którego mają trafić odszyfrowane dane.");
            int bad = Backup.reveal(data, Vault.open(data, keyFile()), Path.of(args[1]));
            out.println("Odszyfrowane dane są w folderze " + Path.of(args[1]).toAbsolutePath() + ". Usuń go, gdy nie będzie już potrzebny.");
            if (bad > 0) {
                out.println("Nie udało się otworzyć plików: " + bad + ". Ich nazwy są wyżej.");
                System.exit(2);
            }
            return;
        }
        FileChannel lockFile = FileChannel.open(data.resolve("blokada"), StandardOpenOption.CREATE, StandardOpenOption.WRITE);
        if (lockFile.tryLock() == null) {
            out.println("Formularze już działają w innym oknie. Użyj tamtego okna albo najpierw je zamknij.");
            System.exit(1);
        }
        String version = version();
        Vault vault;
        try {
            vault = Vault.open(data, keyFile());
        } catch (IOException e) {
            out.println(e.getMessage());
            System.exit(1);
            return;
        }
        if (args.length > 1 && args[0].equals("--przywroc")) {
            out.println("Przywrócone pliki: " + Backup.restore(data, vault, Path.of(args[1])) + ". Poprzednie dane są w folderze kopie. Uruchom teraz program.");
            return;
        }
        boolean copied = true;
        try {
            Path copy = Backup.beforeUpdate(data, vault, version);
            if (copy != null) out.println("Nowa wersja programu. Kopia danych sprzed aktualizacji: " + copy.toAbsolutePath());
        } catch (IOException e) {
            copied = false;
            out.println("Nie udało się zrobić kopii danych przed aktualizacją: " + e.getMessage());
        }
        Store store = new Store(data, vault, starter());
        Auth auth;
        try {
            auth = new Auth(data, vault);
        } catch (IOException e) {
            out.println(e.getMessage());
            System.exit(1);
            return;
        }
        if (store.foundDamage()) auth.note("uszkodzone-dane");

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
                app = new App(store, auth, host, port, publicUrl);
            } catch (BindException e) {
                if (port >= wanted + spare) {
                    out.println("Porty " + wanted + "-" + port + " są zajęte. Zamknij inny program albo ustaw zmienną PORT.");
                    System.exit(1);
                }
            }
        }

        Runtime.getRuntime().addShutdownHook(new Thread(auth::close));
        // Starsze pliki szyfruje dopiero działający program i tylko wtedy, gdy jest już ich kopia.
        if (copied && store.sealOldFiles()) out.println("Formularze i odpowiedzi są od teraz zaszyfrowane.");

        if (!publicUrl.isEmpty()) {
            // Klucz nie trafia do dziennika systemowego.
            out.println("Formularze działają na porcie " + app.port() + ", adres: " + publicUrl);
            if (!auth.hasAccount()) out.println("Klucz do założenia konta organizatora jest w pliku " + data.resolve("klucz.txt").toAbsolutePath());
            return;
        }

        String panel = "http://localhost:" + app.port() + (auth.hasAccount() ? "/" : "/wejscie?klucz=" + auth.setupKey());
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

    /** Plik z kluczem szyfrującym poza folderem danych: z ustawienia SEJF albo od systemd (LoadCredential). */
    private static Path keyFile() throws IOException {
        String own = env("SEJF", "");
        if (!own.isEmpty()) {
            if (!Files.exists(Path.of(own))) throw new IOException("Nie ma pliku z kluczem szyfrującym podanego w SEJF: " + own);
            return Path.of(own);
        }
        String folder = env("CREDENTIALS_DIRECTORY", "");
        return folder.isEmpty() ? null : Path.of(folder, "sejf.klucz");
    }

    private static void recover(PrintStream out, Path data) throws IOException {
        if (!Files.exists(data.resolve("konto.json"))) {
            out.println("Nie ma jeszcze konta. Klucz do jego założenia jest w pliku " + data.resolve("klucz.txt").toAbsolutePath());
            return;
        }
        String key = Auth.issueKey(data);
        out.println();
        out.println("  Klucz do odzyskania dostępu: " + key);
        out.println("  Na stronie logowania wybierz „Nie mogę się zalogować” i wpisz go. Działa raz, przez godzinę.");
        out.println();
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
                h.set("Cross-Origin-Opener-Policy", "same-origin");
                h.set("Cross-Origin-Resource-Policy", "same-origin");
                h.set("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=()");
                if (publicUrl.startsWith("https://")) h.set("Strict-Transport-Security", "max-age=31536000");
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

    static final class HttpError extends RuntimeException {
        final int status;

        HttpError(int status, String message) {
            super(message);
            this.status = status;
        }
    }

    /** Link z okna programu. Działa, dopóki nie ma konta, i prowadzi do jego założenia. */
    private void enter(HttpExchange x) throws IOException {
        String query = x.getRequestURI().getQuery();
        if (query != null && query.startsWith("klucz=")) {
            limit(x, "klucz");
            if (!auth.hasAccount() && auth.isKey(query.substring(6))) cookie(x, "klucz", query.substring(6), 3600);
        }
        x.getResponseHeaders().set("Location", "/");
        x.sendResponseHeaders(302, -1);
    }

    private boolean secure() { return publicUrl.startsWith("https://"); }

    /** Przedrostek __Host- sprawia, że ciasteczka nie nadpisze żadna inna strona z tej samej domeny. Bez czasu znika z zamknięciem przeglądarki. */
    private void cookie(HttpExchange x, String name, String value, long seconds) {
        x.getResponseHeaders().add("Set-Cookie", (secure() ? "__Host-" : "") + name + "=" + value + "; Path=/; HttpOnly; SameSite=Strict"
                + (seconds == 0 ? "" : "; Max-Age=" + Math.max(0, seconds)) + (secure() ? "; Secure" : ""));
    }

    private static String cookie(HttpExchange x, String name) {
        for (String header : x.getRequestHeaders().getOrDefault("Cookie", List.of())) {
            for (String part : header.split(";")) if (part.strip().startsWith(name + "=")) return part.strip().substring(name.length() + 1);
        }
        return null;
    }

    private Auth.Guest guest(HttpExchange x) {
        String prefix = secure() ? "__Host-" : "";
        return new Auth.Guest(client(x), agent(x.getRequestHeaders().getFirst("User-Agent")), cookie(x, prefix + "sesja"), cookie(x, prefix + "urzadzenie"),
                x.getRequestHeaders().getFirst("X-Samo") != null);
    }

    /** Krótki opis urządzenia, na przykład „Chrome, Windows”. */
    static String agent(String header) {
        String a = header == null ? "" : header;
        String browser = a.contains("Edg") ? "Edge" : a.contains("OPR/") ? "Opera" : a.contains("SamsungBrowser") ? "Samsung Internet" : a.contains("Firefox") || a.contains("FxiOS") ? "Firefox"
                : a.contains("Chrome") || a.contains("CriOS") ? "Chrome" : a.contains("Safari") ? "Safari" : "Nieznana przeglądarka";
        String system = a.contains("Android") ? "Android" : a.contains("iPhone") ? "iPhone" : a.contains("iPad") ? "iPad" : a.contains("Windows") ? "Windows"
                : a.contains("Mac OS") ? "Mac" : a.contains("CrOS") ? "Chromebook" : a.contains("Linux") ? "Linux" : "";
        return system.isEmpty() ? browser : browser + ", " + system;
    }

    private void entered(HttpExchange x, Auth.Entry entry) throws IOException {
        cookie(x, "sesja", entry.session(), entry.seconds());
        cookie(x, "urzadzenie", entry.device(), 180 * 86400);
        json(x, 200, Map.of("owner", true));
    }

    private boolean isOwner(HttpExchange x) { return auth.isOwner(guest(x)); }

    private void ownerOnly(HttpExchange x) {
        if (!isOwner(x)) throw new HttpError(401, "To może zrobić tylko organizator.");
    }

    private void api(HttpExchange x, String[] p) throws IOException {
        String route = x.getRequestMethod() + " " + p[0] + "/" + p.length;
        // Przeglądarka sama dopisuje, skąd pochodzi żądanie. Inna strona nie może nic zmienić w imieniu zalogowanej osoby.
        String from = x.getRequestHeaders().getFirst("Sec-Fetch-Site");
        if (!x.getRequestMethod().equals("GET") && from != null && !from.equals("same-origin") && !from.equals("none")) {
            throw new HttpError(403, "To żądanie przyszło z innej strony.");
        }
        switch (route) {
            case "GET me/1" -> json(x, 200, me(x));
            case "POST setup/1" -> {
                Map<String, Object> in = body(x);
                String key = in.get("key") instanceof String given ? given : setupCookie(x);
                Auth.Entry entry = auth.setup(guest(x), key, in.get("name"), in.get("password"));
                cookie(x, "klucz", "", -1);
                if (secure()) x.getResponseHeaders().add("Set-Cookie", "klucz=; Path=/; Max-Age=0");
                entered(x, entry);
            }
            case "POST login/1" -> {
                Map<String, Object> in = body(x);
                Auth.Entry entry = auth.login(guest(x), in.get("name"), in.get("password"), in.get("code"), Boolean.TRUE.equals(in.get("remember")));
                if (entry == null) json(x, 200, Map.of("owner", false, "code", true));
                else entered(x, entry);
            }
            case "POST passkey/1" -> {
                Map<String, Object> in = body(x);
                entered(x, auth.loginWithPasskey(guest(x), passkeys, in, Boolean.TRUE.equals(in.get("remember"))));
            }
            case "GET challenge/1" -> {
                limit(x, "challenge");
                if (!passkeys.possible()) throw new HttpError(400, "Klucze dostępu nie działają pod tym adresem.");
                json(x, 200, Map.of("challenge", passkeys.challenge("login"), "host", passkeys.host));
            }
            case "POST logout/1" -> {
                auth.logout(guest(x));
                cookie(x, "sesja", "", -1);
                json(x, 200, Map.of("ok", true));
            }
            case "GET security/1" -> { ownerOnly(x); json(x, 200, security(x)); }
            case "POST security/2" -> { ownerOnly(x); json(x, 200, change(x, p[1], body(x))); }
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
                String guesses = "haslo" + p[1] + Auth.network(client(x));
                if (submits.containsKey(guesses) && submits.get(guesses).get() >= WRONG_PASSWORDS_PER_MINUTE) throw new HttpError(429, "Za dużo złych haseł. Poczekaj minutę i spróbuj ponownie.");
                try {
                    done(x, edit ? store.edit(p[1], sent.get("ticket"), answers) : store.respond(p[1], answers, sent.get("ticket"), sent.get("password")));
                } catch (Rules.Invalid e) {
                    if (e.fields.containsKey("_haslo")) submits.computeIfAbsent(guesses, k -> new AtomicInteger()).incrementAndGet();
                    throw e;
                }
            }
            case "DELETE forms/3" -> { ownerOnly(x); responsesOnly(p); done(x, store.clear(p[1])); }
            case "PUT forms/4" -> { ownerOnly(x); responsesOnly(p); done(x, store.mark(p[1], p[3], body(x))); }
            case "DELETE forms/4" -> { ownerOnly(x); responsesOnly(p); done(x, store.deleteResponse(p[1], p[3])); }
            default -> throw new HttpError(404, "Nie ma takiego adresu.");
        }
    }

    /** Druga nazwa to ciasteczko z wersji 8, dzięki któremu po aktualizacji nie trzeba szukać klucza. */
    private String setupCookie(HttpExchange x) {
        String key = secure() ? cookie(x, "__Host-klucz") : null;
        return key != null ? key : cookie(x, "klucz");
    }

    private Map<String, Object> me(HttpExchange x) throws IOException {
        boolean owner = isOwner(x);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("owner", owner);
        if (!owner) {
            out.put("account", auth.hasAccount());
            out.put("setup", !auth.hasAccount() && auth.isKey(setupCookie(x)));
            out.put("passkey", passkeys.possible() && auth.hasPasskeys());
            return out;
        }
        out.put("version", version());
        out.put("lan", publicUrl.isEmpty() ? lanAddress(port) : publicUrl);
        out.put("fails", auth.failsBeforeLogin());
        out.put("weak", !auth.hasAppCodes());
        return out;
    }

    private Map<String, Object> security(HttpExchange x) {
        Map<String, Object> out = auth.overview(guest(x), passkeys);
        out.put("https", secure());
        out.put("encrypted", store.allSealed());
        return out;
    }

    private Object change(HttpExchange x, String what, Map<String, Object> in) {
        Auth.Guest who = guest(x);
        switch (what) {
            case "confirm" -> auth.confirm(who, passkeys, in);
            case "password" -> auth.changePassword(who, in.get("password"));
            case "totp-start" -> { return auth.startTotp(who); }
            case "totp-on" -> { return Map.of("codes", auth.enableTotp(who, in.get("code"))); }
            case "totp-off" -> auth.disableTotp(who);
            case "codes" -> { return Map.of("codes", auth.newCodes(who)); }
            case "passkey-start" -> { return auth.startPasskey(who, passkeys); }
            case "passkey-add" -> auth.addPasskey(who, passkeys, in);
            case "passkey-remove" -> auth.removePasskey(who, in.get("id"));
            case "end" -> auth.endSessions(who, in.get("id"));
            case "data-key" -> { return Map.of("key", auth.dataKey(who)); }
            default -> throw new HttpError(404, "Nie ma takiego adresu.");
        }
        return Map.of("ok", true);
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
        String who = what + Auth.network(client(x));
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
