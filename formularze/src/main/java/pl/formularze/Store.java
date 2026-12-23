package pl.formularze;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;

/** Trzyma formularze i odpowiedzi w zwykłych plikach w folderze „dane”. */
final class Store {
    static final int MAX_RESPONSES = 10_000;
    /** Zebrane odpowiedzi są też w pamięci, więc ich rozmiar musi mieć granicę. */
    static final long MAX_RESPONSES_BYTES = 20L * 1024 * 1024;
    private static final String ID = "[a-z0-9-]{3,40}";
    private static final SecureRandom RANDOM = new SecureRandom();

    private final Path formsDir;
    private final Path responsesDir;
    private final Map<String, Map<String, Object>> forms = new LinkedHashMap<>();
    private final Map<String, List<Map<String, Object>>> responses = new LinkedHashMap<>();

    Store(Path root, Map<String, Object> starter) throws IOException {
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
            try {
                Map<String, Object> form = Json.parseObject(read(file));
                form.put("id", id);
                addUnique(form);
                forms.put(id, form);
            } catch (Json.BadJson e) {
                System.err.println("Pomijam uszkodzony plik " + file + ": " + e.getMessage());
                continue;
            }
            List<Map<String, Object>> list = new ArrayList<>();
            Path answers = responsesFile(id);
            if (Files.exists(answers)) {
                String text = read(answers);
                // Urwany ostatni wiersz nie może skleić się z następną odpowiedzią.
                if (!text.isEmpty() && !text.endsWith("\n")) Files.writeString(answers, "\n", StandardOpenOption.APPEND);
                for (String line : text.split("\n")) {
                    if (line.isBlank()) continue;
                    try {
                        list.add(Json.parseObject(line));
                    } catch (Json.BadJson e) {
                        System.err.println("Pomijam uszkodzoną odpowiedź w " + answers);
                    }
                }
            }
            responses.put(id, list);
        }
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
            if (!Rules.unique((String) q.get("type"), q.get("unique"))) continue;
            String question = (String) q.get("id");
            Set<Object> chosen = new HashSet<>();
            for (Map<String, Object> r : responses.get(form.get("id"))) chosen.add(((Map<?, ?>) r.get("answers")).get(question));
            List<Object> gone = new ArrayList<>(Rules.list(q.get("options")));
            gone.retainAll(chosen);
            out.put(question, gone);
        }
        return out;
    }

    /** open, closed (wyłączony przez organizatora), ended (po terminie), full (brak miejsc) albo reserve (zapisy na rezerwę). */
    private String state(Map<String, Object> form) {
        if (!Boolean.TRUE.equals(form.get("accepting"))) return "closed";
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
    synchronized boolean respond(String id, Map<?, ?> answers, Object ticket) {
        Map<String, Object> form = forms.get(id);
        if (form == null) return false;
        List<Map<String, Object>> list = responses.get(id);
        boolean hasTicket = ticket instanceof String t && t.matches("[a-z0-9-]{8,40}");
        if (hasTicket && list.stream().anyMatch(r -> ticket.equals(r.get("ticket")))) return true;
        switch (state(form)) {
            case "closed" -> throw new Rules.Invalid("Ten formularz nie przyjmuje już odpowiedzi.");
            case "ended" -> throw new Rules.Invalid("Termin zapisów już minął.");
            case "full" -> throw new Rules.Invalid("Wszystkie miejsca są już zajęte.");
            default -> { }
        }
        if (list.size() >= MAX_RESPONSES || responsesFile(id).toFile().length() > MAX_RESPONSES_BYTES) throw new Rules.Invalid("Ten formularz zebrał już maksymalną liczbę odpowiedzi.");
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("id", randomId(12));
        if (hasTicket) response.put("ticket", ticket);
        if (state(form).equals("reserve")) response.put("reserve", true);
        response.put("sent", Instant.now().toString());
        response.put("answers", Rules.cleanAnswers(form, answers, taken(form)));
        try {
            Files.writeString(responsesFile(id), Json.write(response) + "\n", StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        list.add(response);
        return true;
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
        StringBuilder b = new StringBuilder();
        for (Map<String, Object> r : left) b.append(Json.write(r)).append('\n');
        replace(responsesFile(id), b.toString());
        responses.put(id, left);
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
        replace(formFile(id), Json.write(form));
        forms.put(id, form);
    }

    /** Najpierw plik tymczasowy, potem podmiana, żeby przerwany zapis nie zniszczył danych. */
    private static void replace(Path file, String content) {
        try {
            Path tmp = file.resolveSibling(file.getFileName() + ".tmp");
            Files.writeString(tmp, content);
            try {
                Files.move(tmp, file, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            } catch (AtomicMoveNotSupportedException e) {
                Files.move(tmp, file, StandardCopyOption.REPLACE_EXISTING);
            }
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
