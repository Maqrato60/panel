package pl.formularze;

import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/** Zasady: jak wygląda poprawny formularz i poprawna odpowiedź. Serwer nie ufa przeglądarce. */
final class Rules {
    static final class Invalid extends RuntimeException {
        final Map<String, Object> fields;

        Invalid(String message) { this(message, Map.of()); }

        Invalid(String message, Map<String, Object> fields) {
            super(message);
            this.fields = fields;
        }
    }

    static final Set<String> TYPES = Set.of("short", "long", "single", "multi", "select", "color", "scale", "date", "time", "number", "info",
            "stars", "email", "rank", "page");
    static final Set<String> CHOICES = Set.of("single", "multi", "select", "color", "rank");
    /** Nagłówki i nowe strony niczego nie pytają. */
    private static final Set<String> SILENT = Set.of("info", "page");
    private static final Pattern EMAIL = Pattern.compile("[^\\s@]+@[^\\s@.]+(\\.[^\\s@.]+)+");
    static final int MAX_QUESTIONS = 100;
    static final int MAX_OPTIONS = 30;
    static final int MAX_OPTION = 200;

    private Rules() { }

    static Map<String, Object> cleanForm(Map<String, Object> in) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("title", text(in.get("title"), 200));
        out.put("description", text(in.get("description"), 4000));
        String theme = text(in.get("theme"), 20);
        out.put("theme", theme.matches("[a-z]{1,20}") ? theme : "slonce");
        out.put("accepting", !Boolean.FALSE.equals(in.get("accepting")));
        out.put("confirmation", text(in.get("confirmation"), 1000));
        out.put("limit", in.get("limit") instanceof Long n ? Math.max(0, Math.min(Store.MAX_RESPONSES, n)) : 0L);
        out.put("opens", instant(in.get("opens"), "Podaj poprawną datę początku zapisów."));
        out.put("closes", instant(in.get("closes"), "Podaj poprawną datę końca zapisów."));
        out.put("event", instant(in.get("event"), "Podaj poprawny termin spotkania."));
        out.put("reserve", Boolean.TRUE.equals(in.get("reserve")));
        out.put("message", text(in.get("message"), 2000));
        out.put("place", text(in.get("place"), 300).strip());
        out.put("password", text(in.get("password"), 100).strip());
        out.put("button", text(in.get("button"), 40).strip());
        out.put("once", Boolean.TRUE.equals(in.get("once")));

        List<Object> questions = new ArrayList<>();
        Set<String> ids = new HashSet<>();
        for (Object o : list(in.get("questions"))) {
            if (!(o instanceof Map<?, ?> q)) throw new Invalid("Pytanie ma zły format.");
            String id = text(q.get("id"), 40);
            if (!id.matches("[a-z0-9-]{1,40}") || !ids.add(id)) throw new Invalid("Pytanie ma zły lub powtórzony identyfikator.");
            Map<String, Object> clean = cleanQuestion(id, q);
            Map<String, Object> when = condition(q.get("when"), questions);
            if (when != null) clean.put("when", when);
            questions.add(clean);
        }
        if (questions.size() > MAX_QUESTIONS) throw new Invalid("Formularz może mieć najwyżej " + MAX_QUESTIONS + " pytań.");
        out.put("questions", questions);
        // Identyfikator pytania o nick, a nie samo „tak”: inna krótka odpowiedź nigdy nie trafi na publiczną listę przypadkiem.
        String crew = text(in.get("crew"), 40);
        boolean known = questions.stream().anyMatch(o -> o instanceof Map<?, ?> q && crew.equals(q.get("id")) && "short".equals(q.get("type")));
        out.put("crew", known ? crew : "");
        return out;
    }

    private static String instant(Object raw, String error) {
        String value = text(raw, 40);
        if (value.isEmpty()) return "";
        try {
            return Instant.parse(value).toString();
        } catch (DateTimeParseException e) {
            throw new Invalid(error);
        }
    }

    /** Warunek „pokaż, gdy w pytaniu id wybrano value”. Może wskazywać tylko wcześniejsze pytanie z opcjami. */
    private static Map<String, Object> condition(Object raw, List<Object> earlier) {
        if (!(raw instanceof Map<?, ?> when)) return null;
        String value = text(when.get("value"), MAX_OPTION).strip();
        for (Object o : earlier) {
            Map<?, ?> q = (Map<?, ?>) o;
            if (q.get("id").equals(when.get("id")) && !"rank".equals(q.get("type")) && list(q.get("options")).contains(value)) {
                Map<String, Object> out = new LinkedHashMap<>();
                out.put("id", q.get("id"));
                out.put("value", value);
                return out;
            }
        }
        return null;
    }

    private static boolean visible(Map<?, ?> q, Map<String, Object> answers) {
        if (!(q.get("when") instanceof Map<?, ?> when)) return true;
        Object answer = answers.get((String) when.get("id"));
        return answer instanceof List<?> l ? l.contains(when.get("value")) : when.get("value").equals(answer);
    }

    private static Map<String, Object> cleanQuestion(String id, Map<?, ?> q) {
        String type = text(q.get("type"), 20);
        if (!TYPES.contains(type)) throw new Invalid("Nieznany rodzaj pytania.");
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("id", id);
        out.put("type", type);
        out.put("title", text(q.get("title"), 500));
        out.put("help", text(q.get("help"), 1000));
        out.put("required", Boolean.TRUE.equals(q.get("required")) && !SILENT.contains(type));
        if (CHOICES.contains(type)) {
            Set<Object> options = new LinkedHashSet<>();
            for (Object o : list(q.get("options"))) {
                String option = text(o, MAX_OPTION).strip();
                if (!option.isEmpty()) options.add(option);
            }
            if (options.size() > MAX_OPTIONS) throw new Invalid("Pytanie może mieć najwyżej " + MAX_OPTIONS + " odpowiedzi.");
            // Bez żadnej opcji wymaganego pytania nie dałoby się wypełnić.
            if (options.isEmpty()) options.add(type.equals("color") ? "Czerwony" : "Odpowiedź 1");
            out.put("options", new ArrayList<>(options));
            out.put("other", Boolean.TRUE.equals(q.get("other")) && (type.equals("single") || type.equals("multi")));
            out.put("unique", unique(type, q.get("unique")));
            out.put("cap", whole(q.get("cap"), Store.MAX_RESPONSES));
            out.put("shuffle", Boolean.TRUE.equals(q.get("shuffle")) && !type.equals("color"));
            if (type.equals("multi")) {
                long most = whole(q.get("pickMax"), MAX_OPTIONS);
                long least = whole(q.get("pickMin"), MAX_OPTIONS);
                out.put("pickMin", most > 0 ? Math.min(least, most) : least);
                out.put("pickMax", most);
            }
        }
        if (type.equals("short") || type.equals("long")) out.put("maxLength", whole(q.get("maxLength"), textLimit(type)));
        if (type.equals("stars")) {
            out.put("min", 1L);
            out.put("max", q.get("max") instanceof Long n ? Math.max(3, Math.min(10, n)) : 5L);
        }
        if (type.equals("number")) {
            Number min = q.get("min") instanceof Number n ? n : null;
            Number max = q.get("max") instanceof Number n ? n : null;
            // Przy odwróconych granicach żadna liczba by nie pasowała.
            boolean swapped = min != null && max != null && min.doubleValue() > max.doubleValue();
            out.put("min", swapped ? max : min);
            out.put("max", swapped ? min : max);
        }
        if (type.equals("scale")) {
            out.put("min", q.get("min") instanceof Long n && n == 0 ? 0L : 1L);
            out.put("max", q.get("max") instanceof Long n ? Math.max(2, Math.min(10, n)) : 5L);
            out.put("minLabel", text(q.get("minLabel"), 60));
            out.put("maxLabel", text(q.get("maxLabel"), 60));
        }
        return out;
    }

    /** Czy każdą opcję może wybrać tylko jedna osoba. Kolor postaci działa tak, dopóki organizator tego nie wyłączy. */
    static boolean unique(String type, Object flag) {
        if (type.equals("color")) return !Boolean.FALSE.equals(flag);
        return Boolean.TRUE.equals(flag) && (type.equals("single") || type.equals("select"));
    }

    /** Ile osób może wybrać tę samą opcję. Zero oznacza brak ograniczenia. */
    static long places(Map<?, ?> q) {
        String type = (String) q.get("type");
        if (unique(type, q.get("unique"))) return 1;
        return CHOICES.contains(type) && !type.equals("rank") && q.get("cap") instanceof Long n ? n : 0;
    }

    private static int textLimit(String type) { return type.equals("long") ? 5000 : 500; }

    private static long whole(Object o, long max) { return o instanceof Long n ? Math.max(0, Math.min(max, n)) : 0; }

    /** Zwraca oczyszczone odpowiedzi albo rzuca Invalid z opisem błędu przy każdym pytaniu. taken: zajęte opcje według pytań. */
    static Map<String, Object> cleanAnswers(Map<String, Object> form, Map<?, ?> in, Map<String, List<Object>> taken) {
        Map<String, Object> out = new LinkedHashMap<>();
        Map<String, Object> errors = new LinkedHashMap<>();
        boolean pageShown = true;
        for (Object o : list(form.get("questions"))) {
            Map<?, ?> q = (Map<?, ?>) o;
            String id = (String) q.get("id");
            // Warunek przy nowej stronie dotyczy wszystkich pytań na niej.
            if ("page".equals(q.get("type"))) pageShown = visible(q, out);
            // Ukryte pytanie nie jest wymagane, a jego odpowiedź przepada.
            if (SILENT.contains((String) q.get("type")) || !pageShown || !visible(q, out)) continue;
            try {
                Object answer = cleanAnswer(q, in.get(id));
                List<?> gone = taken.getOrDefault(id, List.of());
                Object clash = answer instanceof List<?> l ? l.stream().filter(gone::contains).findFirst().orElse(null)
                        : answer != null && gone.contains(answer) ? answer : null;
                if (clash != null) {
                    errors.put(id, "„" + clash + "” jest już zajęte. Wybierz coś innego.");
                } else if (answer instanceof List<?> l && !"rank".equals(q.get("type")) && l.size() < least(q, gone)) {
                    errors.put(id, "Najmniejsza liczba zaznaczeń to " + least(q, gone) + ".");
                } else if (answer != null) out.put(id, answer);
                else if (Boolean.TRUE.equals(q.get("required")) && !allTaken(q, gone)) errors.put(id, "To pytanie jest wymagane.");
            } catch (Invalid e) {
                errors.put(id, e.getMessage());
            }
        }
        if (!errors.isEmpty()) throw new Invalid("Popraw zaznaczone pytania.", errors);
        if (out.isEmpty()) throw new Invalid("Odpowiedz na co najmniej jedno pytanie.");
        return out;
    }

    /** Gdy nie ma już wolnej opcji, wymagane pytanie można pominąć. Inaczej nikt więcej nie wysłałby formularza. */
    private static boolean allTaken(Map<?, ?> q, List<?> gone) {
        return !gone.isEmpty() && !Boolean.TRUE.equals(q.get("other")) && gone.containsAll(list(q.get("options")));
    }

    /** Gdy część opcji jest już zajęta, nie wymagamy więcej zaznaczeń, niż zostało do wyboru. */
    private static long least(Map<?, ?> q, List<?> gone) {
        long free = list(q.get("options")).stream().filter(o -> !gone.contains(o)).count() + (Boolean.TRUE.equals(q.get("other")) ? 1 : 0);
        return Math.min(free, whole(q.get("pickMin"), MAX_OPTIONS));
    }

    private static Object cleanAnswer(Map<?, ?> q, Object raw) {
        String type = (String) q.get("type");
        if (raw == null) return null;
        switch (type) {
            case "multi": {
                Set<Object> picked = new LinkedHashSet<>();
                for (Object o : list(raw)) {
                    String option = option(q, o);
                    if (option != null) picked.add(option);
                }
                long own = picked.stream().filter(p -> !list(q.get("options")).contains(p)).count();
                if (own > 1) throw new Invalid("Wpisz tylko jedną własną odpowiedź.");
                long most = whole(q.get("pickMax"), MAX_OPTIONS);
                if (most > 0 && picked.size() > most) throw new Invalid("Największa liczba zaznaczeń to " + most + ".");
                return picked.isEmpty() ? null : new ArrayList<>(picked);
            }
            case "rank": {
                Set<Object> order = new LinkedHashSet<>();
                for (Object o : list(raw)) {
                    String option = option(q, o);
                    if (option != null) order.add(option);
                }
                return order.isEmpty() ? null : new ArrayList<>(order);
            }
            case "single", "select", "color":
                return option(q, raw);
            case "scale", "stars": {
                if (raw instanceof Long n && n >= (Long) q.get("min") && n <= (Long) q.get("max")) return n;
                throw new Invalid("Wybierz liczbę ze skali.");
            }
            case "number": {
                if (!(raw instanceof Number n) || Math.abs(n.doubleValue()) > 1e12) throw new Invalid("Wpisz liczbę.");
                if (q.get("min") instanceof Number min && n.doubleValue() < min.doubleValue()) throw new Invalid("Najmniejsza możliwa liczba to " + min + ".");
                if (q.get("max") instanceof Number max && n.doubleValue() > max.doubleValue()) throw new Invalid("Największa możliwa liczba to " + max + ".");
                return n;
            }
            default: {
                long own = whole(q.get("maxLength"), textLimit(type));
                String value = limited(raw, own > 0 ? (int) own : textLimit(type));
                if (value.isEmpty()) return null;
                if (type.equals("email") && !EMAIL.matcher(value).matches()) throw new Invalid("Podaj adres e-mail, na przykład ala@example.com.");
                try {
                    if (type.equals("date")) return LocalDate.parse(value).toString();
                    if (type.equals("time")) return LocalTime.parse(value).toString();
                } catch (DateTimeParseException e) {
                    throw new Invalid(type.equals("date") ? "Podaj poprawną datę." : "Podaj poprawną godzinę.");
                }
                return value;
            }
        }
    }

    private static String option(Map<?, ?> q, Object raw) {
        String value = limited(raw, MAX_OPTION);
        if (value.isEmpty()) return null;
        if (list(q.get("options")).contains(value) || Boolean.TRUE.equals(q.get("other"))) return value;
        throw new Invalid("Tej odpowiedzi nie ma już na liście. Wybierz inną.");
    }

    private static String limited(Object raw, int max) {
        if (!(raw instanceof String s)) throw new Invalid("Odpowiedź ma zły format.");
        s = s.strip();
        if (s.length() > max) throw new Invalid("Skróć odpowiedź do " + max + " znaków.");
        return s;
    }

    static List<?> list(Object o) {
        return o instanceof List<?> l ? l : List.of();
    }

    private static String text(Object o, int max) {
        if (!(o instanceof String s)) return "";
        return s.length() > max ? s.substring(0, max) : s;
    }
}
