package pl.formularze;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.net.InetAddress;
import java.net.UnknownHostException;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Base64;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import javax.crypto.Mac;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * Konto organizatora: hasło, kod z aplikacji, klucze dostępu, kody zapasowe, zalogowane urządzenia i dziennik zdarzeń.
 * Wszystko leży w jednym zaszyfrowanym pliku konto.json. Haseł, sesji i kodów zapasowych nie da się z niego odczytać, są tylko ich skróty.
 */
final class Auth {
    /** Zalecenie OWASP dla PBKDF2-HMAC-SHA256. Testy zmniejszają tę liczbę. */
    static int rounds = 600_000;

    private static final long MINUTE = 60_000, HOUR = 60 * MINUTE, DAY = 24 * HOUR;
    /** Po tym czasie od podania hasła zmiana zabezpieczeń wymaga podania go jeszcze raz. */
    private static final long FRESH = 10 * MINUTE;
    private static final long KEY_LIFE = HOUR;
    private static final int FREE_TRIES = 5;
    /**
     * Po tylu próbach na godzinę łącznie z nieznanych urządzeń każda sieć ma już tylko jedną próbę na godzinę. Zgadywanie z wielu
     * adresów naraz nic nie da, a organizator na nowym telefonie nadal się zaloguje.
     */
    private static final int STRANGER_TRIES = 100;
    /** Tyle złych kodów na godzinę z nieznanych urządzeń. Potem działają na nich tylko kody zapasowe i klucze dostępu. */
    private static final int WRONG_CODES = 20;
    private static final int MAX_EVENTS = 150, MAX_SESSIONS = 30, MAX_PASSKEYS = 10;
    private static final String BASE32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
    private static final SecureRandom RANDOM = new SecureRandom();

    private final Path file;
    private final Path keyFile;
    private final Vault vault;
    private final Map<String, Object> state;
    private final Map<String, Tries> tries = new HashMap<>();
    private final Map<String, String> pendingTotp = new HashMap<>();
    /** Znane urządzenia mają osobne miejsce, żeby tłum obcych nie zajął organizatorowi kolejki. */
    private final Semaphore hashing = new Semaphore(2), hashingKnown = new Semaphore(1);
    private long codesSince;
    private int wrongCodes;
    private long strangersSince;
    private int strangers;
    private long savedAt;
    private boolean dirty;

    /** Kto pyta: adres, opis przeglądarki, ciasteczka i czy to strona odpytuje sama z siebie, bez udziału człowieka. */
    record Guest(String ip, String agent, String session, String device, boolean background) { }

    /** Wynik logowania: nowe ciasteczka. */
    record Entry(String session, String device, long seconds) { }

    private static final class Tries {
        int fails;
        long until, last;
    }

    Auth(Path data, Vault vault) throws IOException {
        file = data.resolve("konto.json");
        keyFile = data.resolve("klucz.txt");
        this.vault = vault;
        if (Files.exists(file)) {
            try {
                state = Json.parseObject(vault.open(Files.readString(file), "konto"));
            } catch (Vault.Broken e) {
                // Bez tego podmiana pliku na uszkodzony kasowałaby logowanie.
                throw new IOException("Plik konto.json jest uszkodzony (" + e.getMessage() + "). Przywróć go z kopii albo usuń, żeby założyć konto od nowa.");
            }
        } else {
            state = new LinkedHashMap<>();
        }
        for (String list : List.of("codes", "passkeys", "sessions", "devices", "events")) state.putIfAbsent(list, new ArrayList<>());
        if (!hasAccount()) {
            String saved = Files.exists(keyFile) ? Files.readString(keyFile).strip() : "";
            if (!saved.matches("[A-Za-z0-9]{16,}")) Vault.writePrivate(keyFile, Store.randomId(28));
        }
    }

    // ---- Klucz z pliku: założenie konta albo odzyskanie dostępu ----

    synchronized boolean hasAccount() { return state.get("hash") != null; }

    /** Nowy klucz na godzinę dla osoby, która ma dostęp do plików programu. Działający program sam go zauważy. */
    static String issueKey(Path data) throws IOException {
        String fresh = Store.randomId(28);
        Vault.writePrivate(data.resolve("klucz.txt"), fresh);
        return fresh;
    }

    String setupKey() throws IOException { return Files.readString(keyFile).strip(); }

    boolean isKey(String given) {
        try {
            if (given == null || !Files.exists(keyFile)) return false;
            if (hasAccount() && Files.getLastModifiedTime(keyFile).toMillis() < System.currentTimeMillis() - KEY_LIFE) return false;
            String key = setupKey();
            return key.length() >= 16 && same(key, given.strip());
        } catch (IOException e) {
            return false;
        }
    }

    /** Zakłada konto albo, po odzyskaniu, ustawia je od nowa. Klucz działa raz, a wszystkie stare sesje i zabezpieczenia przepadają. */
    Entry setup(Guest who, String key, Object name, Object password) {
        // Dobry klucz działa mimo blokady po złych hasłach, bo właśnie wtedy jest potrzebny.
        if (!isKey(key)) {
            reserve(who, "k", false);
            failed("zly-klucz", who);
            throw new App.HttpError(401, "Ten klucz nie pasuje albo już wygasł.");
        }
        String login = checkName(name);
        String secret = checkPassword(password, login);
        byte[] salt = random(16);
        byte[] hash = hash(secret, salt, rounds, hashingKnown);
        synchronized (this) {
            // Drugie równoczesne żądanie z tym samym kluczem nie może przejąć konta.
            if (!isKey(key)) throw new App.HttpError(401, "Ten klucz został już użyty.");
            boolean again = hasAccount();
            state.put("name", login);
            putPassword(salt, hash);
            state.remove("totp");
            state.remove("step");
            for (String list : List.of("codes", "passkeys", "sessions", "devices")) state.put(list, new ArrayList<>());
            pendingTotp.clear();
            event(again ? "odzyskanie" : "konto", who);
            Entry entry = open(who, false);
            save(); // konto musi być na dysku, zanim zniknie klucz
            try {
                Files.deleteIfExists(keyFile);
            } catch (IOException e) {
                throw new UncheckedIOException(e);
            }
            return entry;
        }
    }

    // ---- Logowanie ----

    /** Zwraca nową sesję albo null, gdy hasło jest dobre, ale brakuje kodu z aplikacji. */
    Entry login(Guest who, Object name, Object password, Object code, boolean remember) {
        String slot = reserve(who, "", true);
        boolean good = passwordMatches(password, slot) & same(String.valueOf(name).strip().toLowerCase(Locale.ROOT), loginName());
        synchronized (this) {
            if (good && state.get("totp") != null) {
                if (!(code instanceof String c) || c.isBlank()) {
                    unreserve(slot);
                    return null;
                }
                if (!secondStep(c, who, slot.startsWith("d"))) {
                    failed("zly-kod", who);
                    throw new App.HttpError(401, "Ten kod nie pasuje. Wpisz aktualny kod z aplikacji albo jeden z kodów zapasowych.");
                }
            }
            if (!good) {
                failed("zle-haslo", who);
                throw new App.HttpError(401, "Login albo hasło się nie zgadza.");
            }
            forgive(slot);
            event("logowanie", who);
            return open(who, remember);
        }
    }

    Entry loginWithPasskey(Guest who, Passkeys passkeys, Map<String, Object> answer, boolean remember) {
        String slot = reserve(who, "p", false);
        synchronized (this) {
            Map<String, Object> key = passkeys.verify(answer, list("passkeys"), "login");
            if (key == null) {
                failed("zly-klucz-dostepu", who);
                throw new App.HttpError(401, "Tego klucza dostępu nie ma na koncie. Zaloguj się hasłem.");
            }
            key.put("used", Instant.now().toString());
            forgive(slot);
            event("logowanie-kluczem", who);
            return open(who, remember);
        }
    }

    private boolean secondStep(String code, Guest who, boolean known) {
        String clean = code.replaceAll("[\\s-]", "").toUpperCase(Locale.ROOT);
        if (clean.matches("\\d{6}")) {
            long now = System.currentTimeMillis();
            if (now - codesSince > HOUR) {
                codesSince = now;
                wrongCodes = 0;
            }
            // Ktoś, kto zna hasło i ma wiele adresów, nie może zgadywać sześciu cyfr do skutku.
            if (!known && wrongCodes >= WRONG_CODES) {
                throw new App.HttpError(429, "Ktoś zgaduje kody do tego konta. Na nowym urządzeniu użyj teraz kodu zapasowego albo klucza dostępu, a potem zmień hasło.");
            }
            long step = matchingStep((String) state.get("totp"), clean, now);
            // Każdy kod działa raz, więc podejrzany przez ramię jest już bezużyteczny.
            if (step < 0 || step <= (state.get("step") instanceof Long last ? last : -1)) {
                if (!known) wrongCodes++;
                return false;
            }
            state.put("step", step);
            return true;
        }
        if (!strings("codes").remove(digest(clean))) return false;
        event("kod-zapasowy", who);
        return true;
    }

    /** Sesja i ciasteczko znanego urządzenia. Zalogowane urządzenie nie wpada w blokadę wywołaną przez obcych. */
    private Entry open(Guest who, boolean remember) {
        long now = System.currentTimeMillis();
        List<Map<String, Object>> sessions = list("sessions");
        sessions.removeIf(s -> dead(s, now));
        while (sessions.size() >= MAX_SESSIONS) sessions.remove(0);
        String token = Base64.getUrlEncoder().withoutPadding().encodeToString(random(32));
        Map<String, Object> s = new LinkedHashMap<>();
        s.put("id", Store.randomId(12));
        s.put("hash", digest(token));
        s.put("agent", who.agent);
        s.put("ip", who.ip);
        s.put("created", now);
        s.put("seen", now);
        s.put("proved", now);
        s.put("remember", remember);
        sessions.add(s);

        List<Map<String, Object>> devices = list("devices");
        devices.removeIf(d -> (Long) d.get("until") < now || who.device != null && digest(who.device).equals(d.get("hash")));
        while (devices.size() >= MAX_SESSIONS) devices.remove(0);
        String device = Base64.getUrlEncoder().withoutPadding().encodeToString(random(32));
        devices.add(new LinkedHashMap<>(Map.of("hash", digest(device), "until", now + 180 * DAY)));

        // Ile nieudanych prób było od poprzedniego logowania, żeby pokazać to na liście formularzy.
        state.put("fails", state.getOrDefault("failsNow", 0L));
        state.put("failsNow", 0L);
        trySave();
        return new Entry(token, device, remember ? 30 * DAY / 1000 : 0);
    }

    /** Zapamiętana sesja trwa 30 dni (14 bez użycia), zwykła 12 godzin (2 bez użycia). */
    private static boolean dead(Map<String, Object> s, long now) {
        boolean remember = Boolean.TRUE.equals(s.get("remember"));
        return now > (Long) s.get("created") + (remember ? 30 * DAY : 12 * HOUR) || now > (Long) s.get("seen") + (remember ? 14 * DAY : 2 * HOUR);
    }

    private Map<String, Object> session(Guest who) {
        if (who.session == null) return null;
        String hash = digest(who.session);
        long now = System.currentTimeMillis();
        for (Map<String, Object> s : list("sessions")) {
            if (!hash.equals(s.get("hash"))) continue;
            if (dead(s, now)) return null;
            if (!who.background && now - (Long) s.get("seen") > MINUTE) {
                s.put("seen", now);
                s.put("ip", who.ip);
                dirty = true;
                saveLater();
            }
            return s;
        }
        return null;
    }

    synchronized boolean isOwner(Guest who) { return session(who) != null; }

    synchronized void logout(Guest who) {
        Map<String, Object> s = session(who);
        if (s == null) return;
        list("sessions").remove(s);
        event("wylogowanie", who);
        trySave();
    }

    // ---- Zmiany zabezpieczeń ----

    /** Dla ważnych zmian samo zalogowanie nie wystarcza: hasło albo klucz dostępu trzeba podać nie dawniej niż 10 minut temu. */
    private Map<String, Object> fresh(Guest who) {
        Map<String, Object> s = session(who);
        if (s == null) throw new App.HttpError(401, "Zaloguj się ponownie.");
        if (System.currentTimeMillis() - (Long) s.get("proved") > FRESH) throw new App.HttpError(428, "Potwierdź, że to Ty.");
        return s;
    }

    void confirm(Guest who, Passkeys passkeys, Map<String, Object> in) {
        if (!isOwner(who)) throw new App.HttpError(401, "Zaloguj się ponownie.");
        String slot = reserve(who, in.get("password") != null ? "" : "p", in.get("password") != null);
        boolean good;
        if (in.get("password") != null) good = passwordMatches(in.get("password"), slot);
        else synchronized (this) { good = passkeys.verify(in, list("passkeys"), "login") != null; }
        synchronized (this) {
            Map<String, Object> s = session(who);
            if (!good || s == null) {
                failed("zle-haslo", who);
                throw new App.HttpError(400, in.get("password") != null ? "Hasło się nie zgadza." : "Tego klucza dostępu nie ma na koncie.");
            }
            forgive(slot);
            s.put("proved", System.currentTimeMillis());
            save();
        }
    }

    void changePassword(Guest who, Object password) {
        synchronized (this) { fresh(who); }
        String secret = checkPassword(password, loginName());
        byte[] salt = random(16);
        byte[] hash = hash(secret, salt, rounds, hashingKnown);
        synchronized (this) {
            Map<String, Object> mine = fresh(who);
            putPassword(salt, hash);
            list("sessions").removeIf(s -> s != mine);
            keepOnlyDevice(who);
            event("nowe-haslo", who);
            save();
        }
    }

    synchronized Map<String, Object> startTotp(Guest who) {
        Map<String, Object> s = fresh(who);
        String secret = base32(random(20));
        pendingTotp.put((String) s.get("id"), secret);
        return Map.of("secret", secret, "link", "otpauth://totp/Formularze:" + java.net.URLEncoder.encode(loginName(), StandardCharsets.UTF_8).replace("+", "%20")
                + "?secret=" + secret + "&issuer=Formularze");
    }

    /** Włącza kody dopiero wtedy, gdy aplikacja pokazała dobry kod, więc nie da się w ten sposób odciąć sobie dostępu. */
    synchronized List<String> enableTotp(Guest who, Object code) {
        Map<String, Object> s = fresh(who);
        String secret = pendingTotp.get((String) s.get("id"));
        long step = secret == null || !(code instanceof String c) ? -1 : matchingStep(secret, c.replaceAll("\\s", ""), System.currentTimeMillis());
        if (step < 0) throw new App.HttpError(400, "Ten kod nie pasuje. Sprawdź, czy telefon ma dobrą godzinę, i wpisz nowy kod.");
        pendingTotp.remove((String) s.get("id"));
        state.put("totp", secret);
        state.put("step", step);
        event("kody-wlaczone", who);
        return freshCodes();
    }

    synchronized void disableTotp(Guest who) {
        fresh(who);
        state.remove("totp");
        state.remove("step");
        state.put("codes", new ArrayList<>());
        event("kody-wylaczone", who);
        save();
    }

    synchronized List<String> newCodes(Guest who) {
        fresh(who);
        if (state.get("totp") == null) throw new App.HttpError(400, "Najpierw włącz kody z aplikacji.");
        event("nowe-kody-zapasowe", who);
        return freshCodes();
    }

    private List<String> freshCodes() {
        List<String> shown = new ArrayList<>();
        List<Object> saved = new ArrayList<>();
        for (int k = 0; k < 10; k++) {
            String code = base32(random(10)).substring(0, 12);
            saved.add(digest(code));
            shown.add(code.substring(0, 4) + "-" + code.substring(4, 8) + "-" + code.substring(8));
        }
        state.put("codes", saved);
        save();
        return shown;
    }

    synchronized Map<String, Object> startPasskey(Guest who, Passkeys passkeys) {
        Map<String, Object> s = fresh(who);
        if (!passkeys.possible()) throw new App.HttpError(400, "Klucze dostępu działają tylko pod adresem https albo na localhost.");
        if (state.get("user") == null) state.put("user", Store.randomId(20)); // przeglądarka zapamiętuje ten numer zamiast loginu
        save();
        return Map.of("challenge", passkeys.challenge("add" + s.get("id")), "host", passkeys.host, "user", state.get("user"), "name", loginName(),
                "known", list("passkeys").stream().map(k -> k.get("id")).toList());
    }

    synchronized void addPasskey(Guest who, Passkeys passkeys, Map<String, Object> in) {
        Map<String, Object> s = fresh(who);
        Map<String, Object> key = passkeys.register(in, "add" + s.get("id"));
        if (key == null || list("passkeys").stream().anyMatch(k -> k.get("id").equals(key.get("id")))) throw new App.HttpError(400, "Nie udało się dodać klucza dostępu. Spróbuj jeszcze raz.");
        if (list("passkeys").size() >= MAX_PASSKEYS) throw new App.HttpError(400, "Masz już " + MAX_PASSKEYS + " kluczy dostępu. Usuń któryś.");
        key.put("agent", who.agent);
        key.put("added", Instant.now().toString());
        list("passkeys").add(key);
        event("klucz-dodany", who);
        save();
    }

    synchronized void removePasskey(Guest who, Object id) {
        fresh(who);
        if (!list("passkeys").removeIf(k -> k.get("id").equals(id))) throw new App.HttpError(404, "Nie ma już takiego klucza dostępu.");
        event("klucz-usuniety", who);
        save();
    }

    /** Wylogowuje jedno urządzenie albo, bez numeru, wszystkie poza tym. Nie wymaga hasła, bo w razie kłopotów liczy się czas. */
    synchronized void endSessions(Guest who, Object id) {
        Map<String, Object> mine = session(who);
        if (mine == null) throw new App.HttpError(401, "Zaloguj się ponownie.");
        list("sessions").removeIf(s -> s != mine && (id == null || id.equals(s.get("id"))));
        if (id == null) keepOnlyDevice(who);
        event("wylogowanie-innych", who);
        save();
    }

    private void keepOnlyDevice(Guest who) {
        String mine = who.device == null ? "" : digest(who.device);
        list("devices").removeIf(d -> !mine.equals(d.get("hash")));
    }

    synchronized String dataKey(Guest who) {
        fresh(who);
        event("klucz-danych", who);
        save();
        return vault.recoveryKey();
    }

    synchronized Map<String, Object> overview(Guest who, Passkeys passkeys) {
        Map<String, Object> mine = session(who);
        long now = System.currentTimeMillis();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("name", loginName());
        out.put("totp", state.get("totp") != null);
        out.put("codes", (long) strings("codes").size());
        out.put("passkeys", list("passkeys").stream().map(k -> pick(k, "id", "agent", "added", "used")).toList());
        out.put("passkeysPossible", passkeys.possible());
        out.put("separateKey", vault.separate);
        out.put("sessions", list("sessions").stream().filter(s -> !dead(s, now)).map(s -> {
            Map<String, Object> row = pick(s, "id", "agent", "ip", "remember");
            row.put("seen", Instant.ofEpochMilli((Long) s.get("seen")).toString());
            row.put("current", s == mine);
            return row;
        }).toList());
        List<Object> events = new ArrayList<>(list("events"));
        java.util.Collections.reverse(events);
        out.put("events", events);
        return out;
    }

    synchronized boolean hasPasskeys() { return !list("passkeys").isEmpty(); }

    synchronized boolean hasAppCodes() { return state.get("totp") != null; }

    synchronized long failsBeforeLogin() { return state.get("fails") instanceof Long n ? n : 0; }

    synchronized String loginName() { return state.get("name") instanceof String s ? s : ""; }

    synchronized void note(String type) { event(type, new Guest("", "", null, null, false)); trySave(); }

    // ---- Blokada zgadywania ----

    /**
     * Próbę liczy z góry, jako nieudaną, więc wysłanie wielu naraz nic nie daje. Po pięciu trzeba czekać 30 sekund, potem dwa razy
     * dłużej, aż do godziny. Znane urządzenie ma własny licznik, dzięki czemu obcy nie zablokuje organizatora.
     */
    private synchronized String reserve(Guest who, String kind, boolean guessable) {
        long now = System.currentTimeMillis();
        String device = who.device == null ? null : digest(who.device);
        boolean known = device != null && list("devices").stream().anyMatch(d -> device.equals(d.get("hash")) && (Long) d.get("until") > now);
        String slot = kind + (known ? "d" + device : "i" + network(who.ip));
        boolean storm = false;
        tries.values().removeIf(t -> now - t.last > 2 * HOUR);
        Tries t = tries.computeIfAbsent(slot, k -> new Tries());
        if (t.until > now) throw tooMany(t.until - now);
        if (guessable && !known) {
            if (now - strangersSince > HOUR) {
                strangersSince = now;
                strangers = 0;
            }
            storm = ++strangers > STRANGER_TRIES;
        }
        t.last = now;
        t.fails++;
        if (storm) t.until = now + HOUR;
        else if (t.fails >= FREE_TRIES) t.until = now + Math.min(HOUR, 30_000L << Math.min(10, t.fails - FREE_TRIES));
        return slot;
    }

    private static App.HttpError tooMany(long ms) {
        long seconds = (ms + 999) / 1000;
        return new App.HttpError(429, "Za dużo nieudanych prób. Spróbuj ponownie za " + (seconds < 90 ? seconds + " s." : (seconds + 59) / 60 + " min."));
    }

    private synchronized void unreserve(String slot) {
        Tries t = tries.get(slot);
        if (t == null) return;
        t.fails--;
        t.until = 0;
    }

    private synchronized void forgive(String slot) { tries.remove(slot); }

    /** Dostawca daje zwykle całą sieć /64 adresów IPv6 jednej osobie, więc liczy się sieć, a nie pojedynczy adres. */
    static String network(String ip) {
        if (!ip.contains(":") || !ip.matches("[0-9a-fA-F:.%a-z]+")) return ip;
        try {
            byte[] b = InetAddress.getByName(ip).getAddress();
            return b.length == 16 ? HexFormat.of().formatHex(b, 0, 8) : ip;
        } catch (UnknownHostException e) {
            return ip;
        }
    }

    private synchronized void failed(String type, Guest who) {
        state.put("failsNow", (state.get("failsNow") instanceof Long n ? n : 0) + 1);
        event(type, who);
        dirty = true;
        saveLater();
    }

    // ---- Dziennik ----

    /** Powtórzenia tego samego z jednego adresu zlewają się w jeden wpis, żeby atak nie wypchnął ważnych wpisów z dziennika. */
    private void event(String type, Guest who) {
        List<Map<String, Object>> events = list("events");
        if (type.startsWith("zl") || type.startsWith("uszk")) {
            for (int k = events.size() - 1; k >= 0; k--) {
                Map<String, Object> e = events.get(k);
                if (!type.equals(e.get("type")) || !who.ip.equals(e.get("ip"))) continue;
                e.put("count", (e.get("count") instanceof Long n ? n : 1) + 1);
                e.put("at", Instant.now().toString());
                events.add(events.remove(k));
                return;
            }
        }
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("type", type);
        e.put("at", Instant.now().toString());
        e.put("ip", who.ip);
        e.put("agent", who.agent);
        events.add(e);
        trim(events, true);
        trim(events, false);
    }

    private static void trim(List<Map<String, Object>> events, boolean bad) {
        long over = events.stream().filter(e -> ((String) e.get("type")).startsWith("zl") == bad).count() - MAX_EVENTS;
        for (int k = 0; over > 0 && k < events.size(); ) {
            if (((String) events.get(k).get("type")).startsWith("zl") != bad) { k++; continue; }
            events.remove(k);
            over--;
        }
    }

    // ---- Hasła i kody ----

    private static String checkName(Object given) {
        String name = given instanceof String s ? s.strip().toLowerCase(Locale.ROOT) : "";
        if (!name.matches("[\\p{L}\\p{N}._@-]{3,40}")) throw new App.HttpError(400, "Login musi mieć od 3 do 40 liter lub cyfr, bez spacji.");
        return name;
    }

    static String checkPassword(Object given, String name) {
        if (!(given instanceof String p) || p.length() < 12) throw new App.HttpError(400, "Hasło musi mieć co najmniej 12 znaków. Dobrze działa kilka przypadkowych słów.");
        if (p.length() > 200) throw new App.HttpError(400, "Hasło może mieć najwyżej 200 znaków.");
        String low = p.toLowerCase(Locale.ROOT);
        int inRow = 0;
        for (int k = 1; k < low.length(); k++) if (Math.abs(low.charAt(k) - low.charAt(k - 1)) <= 1) inRow++;
        boolean keyboard = List.of("qwerty", "asdfgh", "zxcvbn", "password", "haslo", "hasło", "123456", "amongus", "formularz").stream()
                .anyMatch(w -> low.contains(w) && low.replace(w, "").length() < 8);
        if (low.chars().distinct().count() < 6 || inRow > low.length() / 2 || keyboard || !name.isEmpty() && low.contains(name) && low.length() - name.length() < 8) {
            throw new App.HttpError(400, "To hasło łatwo zgadnąć. Użyj na przykład czterech przypadkowych słów.");
        }
        return p;
    }

    private void putPassword(byte[] salt, byte[] hash) {
        state.put("salt", HexFormat.of().formatHex(salt));
        state.put("hash", HexFormat.of().formatHex(hash));
        state.put("rounds", (long) rounds);
    }

    private boolean passwordMatches(Object given, String slot) {
        String salt, saved;
        long count;
        synchronized (this) {
            if (!hasAccount()) return false;
            salt = (String) state.get("salt");
            saved = (String) state.get("hash");
            count = (Long) state.get("rounds");
        }
        if (!(given instanceof String p) || p.length() > 200) return false;
        boolean good;
        try {
            good = MessageDigest.isEqual(hash(p, HexFormat.of().parseHex(salt), (int) count, slot.startsWith("d") ? hashingKnown : hashing), HexFormat.of().parseHex(saved));
        } catch (App.HttpError busy) {
            unreserve(slot); // hasła nikt nie sprawdził, więc to nie była zła próba
            throw busy;
        }
        synchronized (this) { return good && saved.equals(state.get("hash")); } // hasło mogło się w międzyczasie zmienić
    }

    /** Liczenie skrótu celowo trwa, więc najwyżej kilka naraz, żeby logowaniem nie dało się zająć całego serwera. */
    private byte[] hash(String password, byte[] salt, int count, Semaphore queue) {
        try {
            if (!queue.tryAcquire(5, TimeUnit.SECONDS)) throw new App.HttpError(429, "Serwer jest zajęty. Spróbuj za chwilę.");
            try {
                String normal = java.text.Normalizer.normalize(password, java.text.Normalizer.Form.NFC);
                return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(new PBEKeySpec(normal.toCharArray(), salt, count, 256)).getEncoded();
            } finally {
                queue.release();
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new App.HttpError(503, "Program właśnie się zamyka.");
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Kod z aplikacji (RFC 6238). Przyjmuje też sąsiednie 30 sekund, bo zegary bywają rozjechane. Zwraca numer okna albo -1. */
    static long matchingStep(String secret, String code, long now) {
        long step = now / 30_000;
        for (long s = step - 1; s <= step + 1; s++) if (same(totp(secret, s), code)) return s;
        return -1;
    }

    static String totp(String secret, long step) {
        try {
            Mac mac = Mac.getInstance("HmacSHA1");
            mac.init(new SecretKeySpec(fromBase32(secret), "HmacSHA1"));
            byte[] h = mac.doFinal(ByteBuffer.allocate(8).putLong(step).array());
            int at = h[19] & 15;
            int number = ByteBuffer.wrap(h, at, 4).getInt() & 0x7fffffff;
            return String.format("%06d", number % 1_000_000);
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    private static String base32(byte[] bytes) {
        StringBuilder b = new StringBuilder();
        int buffer = 0, bits = 0;
        for (byte x : bytes) {
            buffer = (buffer << 8 | x & 0xff) & 0xffff;
            bits += 8;
            while (bits >= 5) {
                b.append(BASE32.charAt(buffer >> bits - 5 & 31));
                bits -= 5;
            }
        }
        return b.toString();
    }

    private static byte[] fromBase32(String text) {
        ByteBuffer out = ByteBuffer.allocate(text.length() * 5 / 8);
        int buffer = 0, bits = 0;
        for (char c : text.toCharArray()) {
            buffer = (buffer << 5 | BASE32.indexOf(c)) & 0xffff;
            bits += 5;
            if (bits >= 8) {
                out.put((byte) (buffer >> bits - 8));
                bits -= 8;
            }
        }
        return out.array();
    }

    static byte[] sha256(byte[] bytes) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(bytes);
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Dla losowych wartości (sesje, kody zapasowe) wystarcza zwykły skrót, bo nie da się ich zgadywać. */
    private static String digest(String text) { return HexFormat.of().formatHex(sha256(text.getBytes(StandardCharsets.UTF_8))); }

    private static boolean same(String a, String b) {
        return MessageDigest.isEqual(a.getBytes(StandardCharsets.UTF_8), b.getBytes(StandardCharsets.UTF_8));
    }

    private static byte[] random(int length) {
        byte[] bytes = new byte[length];
        RANDOM.nextBytes(bytes);
        return bytes;
    }

    // ---- Plik ----

    @SuppressWarnings("unchecked")
    private List<Map<String, Object>> list(String name) { return (List<Map<String, Object>>) state.get(name); }

    @SuppressWarnings("unchecked")
    private List<Object> strings(String name) { return (List<Object>) state.get(name); }

    private static Map<String, Object> pick(Map<String, Object> from, String... names) {
        Map<String, Object> out = new LinkedHashMap<>();
        for (String name : names) out.put(name, from.get(name));
        return out;
    }

    private synchronized void save() {
        Store.replace(file, vault.seal(Json.write(state), "konto"));
        savedAt = System.currentTimeMillis();
        dirty = false;
    }

    /** Drobiazgi (ostatnia aktywność, nieudane próby) zapisuje najwyżej co 10 sekund. Reszta trafi do pliku przy zamykaniu. */
    private void saveLater() {
        if (System.currentTimeMillis() - savedAt > 10_000) trySave();
    }

    /** Pełny dysk nie może odciąć organizatora od panelu. Zmiana zostaje w pamięci i zapisze się przy następnej okazji. */
    private void trySave() {
        try {
            save();
        } catch (UncheckedIOException e) {
            savedAt = System.currentTimeMillis();
            dirty = true;
            System.err.println("Nie udało się zapisać konto.json: " + e.getMessage());
        }
    }

    synchronized void close() { if (dirty) trySave(); }
}
