package pl.formularze;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;

/** Trzyma formularze i odpowiedzi w plikach w folderze „dane”, zaszyfrowane kluczem z sejfu. */
final class Store {
    static final int MAX_RESPONSES = 10_000;
    /** Zebrane odpowiedzi są też w pamięci, więc ich rozmiar musi mieć granicę. */
    static final long MAX_RESPONSES_BYTES = 28L * 1024 * 1024;
    private static final String ID = "[a-z0-9-]{3,40}";
    private static final SecureRandom RANDOM = new SecureRandom();

    private final Vault vault;
    private final Path damagedDir;
    private final Path formsDir;
    private final Path responsesDir;
    private final Map<String, Map<String, Object>> forms = new LinkedHashMap<>();
    private final Map<String, List<Map<String, Object>>> responses = new LinkedHashMap<>();
    /** Formularze, których pliki trzeba zapisać od nowa, bo pochodzą sprzed szyfrowania. */
    private final Set<String> plainForms = new HashSet<>(), plainResponses = new HashSet<>();
    /** Jawne pliki formularzy, których nie da się wczytać. */
    private final Set<String> badPlainForms = new HashSet<>();
    private boolean damaged;

    private final Path root;

    Store(Path root, Vault vault, Map<String, Object> starter) throws IOException {
        this.root = root;
        this.vault = vault;
        damagedDir = root.resolve("uszkodzone");
        formsDir = root.resolve("formularze");
        responsesDir = root.resolve("odpowiedzi");
        boolean firstRun = !Files.exists(formsDir);
        Files.createDirectories(formsDir);
        Files.createDirectories(responsesDir);
        if (firstRun && starter != null) save((String) starter.get("id"), starter);
        load();
    }

    private void load() throws IOException {
        List<Path> files;
        try (Stream<Path> s = Files.list(formsDir)) {
            files = s.filter(p -> p.getFileName().toString().endsWith(".json")).toList();
        }
        for (Path file : files) {
            String id = file.getFileName().toString().replaceFirst("\\.json$", "");
            if (!id.matches(ID)) continue;
            String saved = read(file);
            try {
                if (!Vault.isSealed(saved)) plainForms.add(id);
                Map<String, Object> form = Json.parseObject(reveal(saved, "formularz:" + id));
                form.put("id", id);
                addUnique(form);
                forms.put(id, form);
            } catch (Json.BadJson | Vault.Broken e) {
                damaged = true;
                if (!Vault.isSealed(saved)) badPlainForms.add(id);
                System.err.println("Pomijam uszkodzony plik " + file + ": " + e.getMessage());
                continue;
            }
            List<Map<String, Object>> list = new ArrayList<>();
            Path answers = responsesFile(id);
            if (Files.exists(answers)) {
                String text = read(answers);
                // Urwany ostatni wiersz nie może skleić się z następną odpowiedzią.
                if (!text.isEmpty() && !text.endsWith("\n")) Files.writeString(answers, "\n", StandardOpenOption.APPEND);
                int bad = 0;
                for (String line : text.split("\n")) {
                    if (line.isBlank()) continue;
                    if (!Vault.isSealed(line)) plainResponses.add(id);
                    try {
                        list.add(Json.parseObject(reveal(line, "odpowiedzi:" + id)));
                    } catch (Json.BadJson | Vault.Broken e) {
                        bad++;
                    }
                }
                if (bad > 0) {
                    setAside(answers);
                    System.err.println("Pomijam uszkodzone odpowiedzi (" + bad + ") w " + answers + ". Kopia całego pliku jest w folderze uszkodzone.");
                    rewrite(id, list); // bez tego każdy start robiłby następną kopię
                }
            }
            responses.put(id, list);
        }
    }

    /** Jawne pliki wczytuje tylko przy przejściu ze starszej wersji. Później są traktowane jak podrzucone. */
    private String reveal(String saved, String context) {
        return Vault.isSealed(saved) || vault.allSealed() ? vault.open(saved, context) : saved;
    }

    /** Następny zapis pominąłby nieczytelne wiersze, dlatego najpierw cały plik trafia do folderu „uszkodzone”. */
    private void setAside(Path answers) throws IOException {
        damaged = true;
        Files.createDirectories(damagedDir);
        Path kept = damagedDir.resolve(Instant.now().toString().replaceAll("[:.]", "-") + "_" + answers.getFileName() + ".sejf");
        Vault.createPrivate(kept);
        try (var out = vault.sealing(Files.newOutputStream(kept), "uszkodzone")) { Files.copy(answers, out); }
    }

    /** Czy przy wczytywaniu trafiły się pliki uszkodzone albo zmienione poza programem. */
    boolean foundDamage() { return damaged; }

    /** Szyfruje pliki zapisane przez starszą wersję. Przerwane w połowie, dokończy się przy następnym starcie. */
    synchronized boolean sealOldFiles() {
        boolean any = !plainForms.isEmpty() || !plainResponses.isEmpty();
        for (String id : plainForms) if (forms.containsKey(id)) save(id, forms.get(id));
        for (String id : plainResponses) if (responses.containsKey(id)) rewrite(id, responses.get(id));
        plainForms.clear();
        plainResponses.clear();
        try {
            // Nieczytelne jawne pliki trafiają zaszyfrowane do folderu „uszkodzone”, żeby nic nie zostało na wierzchu.
            for (String id : badPlainForms) {
                setAside(formFile(id));
                Files.delete(formFile(id));
                if (vault.allSealed() || !Files.exists(responsesFile(id))) continue;
                setAside(responsesFile(id));
                Files.delete(responsesFile(id));
            }
            badPlainForms.clear();
            if (!vault.allSealed()) vault.finish(root);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        return any;
    }

    synchronized boolean allSealed() { return vault.allSealed() && !Backup.hasPlainCopies(root); }

    private String line(String id, Map<String, Object> response) {
        return vault.seal(Json.write(response), "odpowiedzi:" + id) + "\n";
    }

    /** Formularze zapisane przed wprowadzeniem zajętych opcji nie mają jeszcze tego ustawienia. */
    @SuppressWarnings("unchecked")
    private static void addUnique(Map<String, Object> form) {
        for (Object o : Rules.list(form.get("questions"))) {
            if (o instanceof Map<?, ?> q && "color".equals(q.get("type")) && !q.containsKey("unique")) {
                ((Map<String, Object>) q).put("unique", true);
            }
        }
    }

    /** Opcje, których nikt więcej nie może wybrać. Zawiera tylko nazwy opcji, nigdy własnych odpowiedzi ludzi. */
    private Map<String, List<Object>> taken(Map<String, Object> form) {
        Map<String, List<Object>> out = new LinkedHashMap<>();
        for (Object o : Rules.list(form.get("questions"))) {
            Map<?, ?> q = (Map<?, ?>) o;
            long places = Rules.places(q);
            if (places == 0) continue;
            String question = (String) q.get("id");
            Map<Object, Long> chosen = new HashMap<>();
            for (Map<String, Object> r : responses.get(form.get("id"))) {
                for (Object pick : picks(r, question)) chosen.merge(pick, 1L, Long::sum);
            }
            List<Object> gone = new ArrayList<>(Rules.list(q.get("options")));
            gone.removeIf(option -> chosen.getOrDefault(option, 0L) < places);
            out.put(question, gone);
        }
        return out;
    }

    private static List<?> picks(Map<String, Object> response, String question) {
        Object answer = ((Map<?, ?>) response.get("answers")).get(question);
        return answer instanceof List<?> l ? l : answer == null ? List.of() : List.of(answer);
    }

    /** soon (przed początkiem zapisów), open, closed (wyłączony przez organizatora), ended (po terminie), full (brak miejsc) albo reserve (zapisy na rezerwę). */
    private String state(Map<String, Object> form) {
        if (!Boolean.TRUE.equals(form.get("accepting"))) return "closed";
        if (form.get("opens") instanceof String o && !o.isEmpty() && Instant.now().isBefore(Instant.parse(o))) return "soon";
        if (form.get("closes") instanceof String c && !c.isEmpty() && !Instant.now().isBefore(Instant.parse(c))) return "ended";
        long limit = limit(form);
        return limit > 0 && responses.get(form.get("id")).size() >= limit ? (Boolean.TRUE.equals(form.get("reserve")) ? "reserve" : "full") : "open";
    }

    private static long limit(Map<String, Object> form) {
        return form.get("limit") instanceof Long n ? n : 0;
    }

    /**
     * Czy zgłoszenie o tym numerze (od zera) czeka na rezerwie. Kto zapisał się na zwykłe miejsce, zachowuje je po zmniejszeniu
     * limitu, chyba że organizator prowadzi listę rezerwową.
     */
    private static boolean isReserve(Map<String, Object> form, Map<String, Object> response, int at) {
        long limit = limit(form);
        return limit > 0 && at >= limit && (Boolean.TRUE.equals(form.get("reserve")) || Boolean.TRUE.equals(response.get("reserve")));
    }

    /** Lista zapisanych dla osób z linkiem: tylko nick i kolor, nigdy inne odpowiedzi. */
    private List<Object> crew(Map<String, Object> form) {
        String name = (String) form.get("crew");
        String color = firstColor(form);
        List<Object> out = new ArrayList<>();
        int place = 0;
        for (Map<String, Object> r : responses.get(form.get("id"))) {
            place++;
            Map<?, ?> answers = (Map<?, ?>) r.get("answers");
            if (!(answers.get(name) instanceof String nick)) continue;
            Map<String, Object> person = new LinkedHashMap<>();
            person.put("name", nick.length() > 40 ? nick.substring(0, 40) : nick);
            if (color != null && answers.get(color) instanceof String c) person.put("color", c);
            if (isReserve(form, r, place - 1)) person.put("reserve", true);
            out.add(person);
        }
        return out;
    }

    private static String firstColor(Map<String, Object> form) {
        for (Object o : Rules.list(form.get("questions"))) {
            if (o instanceof Map<?, ?> q && "color".equals(q.get("type"))) return (String) q.get("id");
        }
        return null;
    }

    /** Formularz razem z zajętymi opcjami, tak jak widzi go osoba, która go wypełnia. */
    synchronized Map<String, Object> view(String id, boolean owner) {
        Map<String, Object> form = forms.get(id);
        if (form == null) return null;
        Map<String, Object> out = new LinkedHashMap<>(form);
        // Wiadomość (np. kod pokoju) dostają tylko zapisani, przez mine().
        if (!owner) out.remove("message");
        if (form.get("password") instanceof String p && !p.isEmpty()) out.put("locked", true);
        if (!owner) out.remove("password");
        out.put("taken", taken(form));
        out.put("state", state(form));
        out.put("now", Instant.now().toString());
        if (limit(form) > 0) out.put("left", Math.max(0, limit(form) - responses.get(id).size()));
        if (form.get("crew") instanceof String c && !c.isEmpty()) out.put("people", crew(form));
        return out;
    }

    /** Uszkodzone znaki zamienia na „�”, zamiast zatrzymywać cały program. */
    private static String read(Path file) throws IOException {
        return new String(Files.readAllBytes(file), StandardCharsets.UTF_8);
    }

    synchronized List<Object> list() {
        List<Object> out = new ArrayList<>();
        forms.values().stream()
                .sorted(Comparator.comparing((Map<String, Object> f) -> String.valueOf(f.get("updated"))).reversed())
                .forEach(f -> {
                    Map<String, Object> row = new LinkedHashMap<>();
                    for (String key : List.of("id", "title", "theme", "accepting", "updated")) row.put(key, f.get(key));
                    row.put("state", state(f));
                    row.put("limit", limit(f));
                    row.put("responses", (long) responses.get(f.get("id")).size());
                    out.add(row);
                });
        return out;
    }

    synchronized Map<String, Object> get(String id) {
        return forms.get(id);
    }

    synchronized Map<String, Object> create(Map<String, Object> input) {
        String id = randomId(10);
        Map<String, Object> form = stamped(id, Rules.cleanForm(input));
        responses.put(id, new ArrayList<>());
        save(id, form);
        return form;
    }

    synchronized Map<String, Object> update(String id, Map<String, Object> input) {
        if (!forms.containsKey(id)) return null;
        Map<String, Object> form = stamped(id, Rules.cleanForm(input));
        save(id, form);
        return form;
    }

    synchronized boolean delete(String id) {
        if (!forms.containsKey(id)) return false;
        try {
            Files.deleteIfExists(formFile(id));
            Files.deleteIfExists(responsesFile(id));
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        forms.remove(id);
        responses.remove(id);
        return true;
    }

    synchronized List<Object> responses(String id) {
        return forms.containsKey(id) ? new ArrayList<>(responses.get(id)) : null;
    }

    /** Bilet to losowy numer nadany przez stronę: ponowna próba po zerwanym połączeniu nie zapisze się drugi raz. */
    synchronized boolean respond(String id, Map<?, ?> answers, Object ticket, Object password) {
        Map<String, Object> form = forms.get(id);
        if (form == null) return false;
        List<Map<String, Object>> list = responses.get(id);
        boolean hasTicket = ticket instanceof String t && t.matches("[a-z0-9-]{8,40}");
        if (hasTicket && list.stream().anyMatch(r -> ticket.equals(r.get("ticket")))) return true;
        switch (state(form)) {
            case "soon", "closed", "ended" -> throw notNow(form);
            case "full" -> throw new Rules.Invalid("Wszystkie miejsca są już zajęte.");
            default -> { }
        }
        if (list.size() >= MAX_RESPONSES || tooBig(id)) throw new Rules.Invalid("Ten formularz zebrał już maksymalną liczbę odpowiedzi.");
        if (form.get("password") instanceof String p && !p.isEmpty() && !(password instanceof String given && p.equals(given.strip()))) {
            throw new Rules.Invalid("Popraw zaznaczone pytania.", Map.of("_haslo", "To hasło nie pasuje. Zapytaj o nie organizatora."));
        }
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("id", randomId(12));
        if (hasTicket) response.put("ticket", ticket);
        if (state(form).equals("reserve")) response.put("reserve", true);
        response.put("sent", Instant.now().toString());
        response.put("answers", Rules.cleanAnswers(form, answers, taken(form)));
        try {
            Files.writeString(responsesFile(id), line(id, response), StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        list.add(response);
        return true;
    }

    private static Rules.Invalid notNow(Map<String, Object> form) {
        if (!Boolean.TRUE.equals(form.get("accepting"))) return new Rules.Invalid("Ten formularz nie przyjmuje już odpowiedzi.");
        boolean soon = form.get("opens") instanceof String o && !o.isEmpty() && Instant.now().isBefore(Instant.parse(o));
        return new Rules.Invalid(soon ? "Zapisy jeszcze się nie zaczęły." : "Termin zapisów już minął.");
    }

    private boolean tooBig(String id) { return responsesFile(id).toFile().length() > MAX_RESPONSES_BYTES; }

    /** Poprawione odpowiedzi osoby, która zna swój bilet. Miejsce w kolejce się nie zmienia, a własne opcje może zachować. */
    synchronized boolean edit(String id, Object ticket, Map<?, ?> answers) {
        int at = indexOf(id, ticket);
        if (at < 0) return false;
        Map<String, Object> form = forms.get(id);
        if (List.of("soon", "closed", "ended").contains(state(form))) throw notNow(form);
        if (tooBig(id)) throw new Rules.Invalid("Ten formularz zebrał już maksymalną liczbę odpowiedzi.");
        Map<String, Object> old = responses.get(id).get(at);
        Map<String, List<Object>> taken = taken(form);
        taken.forEach((question, gone) -> gone.removeAll(picks(old, question)));
        Map<String, Object> changed = new LinkedHashMap<>(old);
        changed.put("answers", Rules.cleanAnswers(form, answers, taken));
        changed.put("edited", Instant.now().toString());
        swap(id, at, changed);
        return true;
    }

    /** Notatki organizatora przy zgłoszeniu: obecność i dopisek. Osoba zapisana ich nie widzi. */
    synchronized boolean mark(String id, String responseId, Map<String, Object> in) {
        if (!forms.containsKey(id)) return false;
        List<Map<String, Object>> list = responses.get(id);
        for (int k = 0; k < list.size(); k++) {
            if (!responseId.equals(list.get(k).get("id"))) continue;
            Map<String, Object> changed = new LinkedHashMap<>(list.get(k));
            if (in.get("here") instanceof Boolean here) changed.put("here", here);
            if (in.get("note") instanceof String note) changed.put("note", note.length() > 500 ? note.substring(0, 500) : note);
            swap(id, k, changed);
            return true;
        }
        return false;
    }

    synchronized boolean clear(String id) {
        if (!forms.containsKey(id)) return false;
        rewrite(id, new ArrayList<>());
        return true;
    }

    private void swap(String id, int at, Map<String, Object> response) {
        List<Map<String, Object>> list = new ArrayList<>(responses.get(id));
        list.set(at, response);
        rewrite(id, list);
    }

    private void rewrite(String id, List<Map<String, Object>> list) {
        StringBuilder b = new StringBuilder();
        for (Map<String, Object> r : list) b.append(line(id, r));
        replace(responsesFile(id), b.toString());
        responses.put(id, list);
    }

    /** Zgłoszenia osoby, która zna swoje bilety: miejsce w kolejce i wiadomość od organizatora. Nieznane bilety pomija. */
    synchronized List<Object> mine(String id, List<?> tickets) {
        Map<String, Object> form = forms.get(id);
        if (form == null) return null;
        Set<Object> wanted = new HashSet<>(tickets);
        List<Object> found = new ArrayList<>();
        int at = 0;
        long queue = 0;
        for (Map<String, Object> r : responses.get(id)) {
            boolean reserve = isReserve(form, r, at++);
            if (reserve) queue++;
            if (!(r.get("ticket") instanceof String ticket) || !wanted.contains(ticket)) continue;
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("ticket", ticket);
            out.put("place", (long) at);
            out.put("reserve", reserve);
            if (reserve) out.put("queue", queue);
            else out.put("message", form.get("message"));
            out.put("answers", r.get("answers"));
            found.add(out);
        }
        return found;
    }

    synchronized boolean withdraw(String id, Object ticket) {
        int at = indexOf(id, ticket);
        return at >= 0 && deleteResponse(id, (String) responses.get(id).get(at).get("id"));
    }

    private int indexOf(String id, Object ticket) {
        if (!forms.containsKey(id) || !(ticket instanceof String)) return -1;
        List<Map<String, Object>> list = responses.get(id);
        for (int k = 0; k < list.size(); k++) if (ticket.equals(list.get(k).get("ticket"))) return k;
        return -1;
    }

    synchronized boolean deleteResponse(String id, String responseId) {
        if (!forms.containsKey(id)) return false;
        List<Map<String, Object>> left = new ArrayList<>(responses.get(id));
        if (!left.removeIf(r -> responseId.equals(r.get("id")))) return false;
        rewrite(id, left);
        return true;
    }

    private static Map<String, Object> stamped(String id, Map<String, Object> clean) {
        Map<String, Object> form = new LinkedHashMap<>();
        form.put("id", id);
        form.putAll(clean);
        form.put("updated", Instant.now().toString());
        return form;
    }

    private void save(String id, Map<String, Object> form) {
        replace(formFile(id), vault.seal(Json.write(form), "formularz:" + id));
        forms.put(id, form);
    }

    static void replace(Path file, String content) {
        try {
            Vault.writePrivate(file, content);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private Path formFile(String id) { return formsDir.resolve(id + ".json"); }

    private Path responsesFile(String id) { return responsesDir.resolve(id + ".jsonl"); }

    static String randomId(int length) {
        StringBuilder b = new StringBuilder();
        for (int k = 0; k < length; k++) b.append(Character.forDigit(RANDOM.nextInt(36), 36));
        return b.toString();
    }
}
