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

    static final Set<String> TYPES = Set.of("short", "long", "single", "multi", "select", "color", "scale", "date", "time", "number", "info");
    static final Set<String> CHOICES = Set.of("single", "multi", "select", "color");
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
        out.put("closes", instant(in.get("closes"), "Podaj poprawną datę końca zapisów."));
        out.put("event", instant(in.get("event"), "Podaj poprawny termin spotkania."));
        out.put("reserve", Boolean.TRUE.equals(in.get("reserve")));
        out.put("message", text(in.get("message"), 2000));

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
            if (q.get("id").equals(when.get("id")) && list(q.get("options")).contains(value)) {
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
        out.put("required", Boolean.TRUE.equals(q.get("required")) && !type.equals("info"));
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

    /** Zwraca oczyszczone odpowiedzi albo rzuca Invalid z opisem błędu przy każdym pytaniu. taken: zajęte opcje według pytań. */
    static Map<String, Object> cleanAnswers(Map<String, Object> form, Map<?, ?> in, Map<String, List<Object>> taken) {
        Map<String, Object> out = new LinkedHashMap<>();
        Map<String, Object> errors = new LinkedHashMap<>();
        for (Object o : list(form.get("questions"))) {
            Map<?, ?> q = (Map<?, ?>) o;
            String id = (String) q.get("id");
            // Ukryte pytanie nie jest wymagane, a jego odpowiedź przepada.
            if ("info".equals(q.get("type")) || !visible(q, out)) continue;
            try {
                Object answer = cleanAnswer(q, in.get(id));
                List<?> gone = taken.getOrDefault(id, List.of());
                if (answer != null && gone.contains(answer)) {
                    errors.put(id, "„" + answer + "” jest już zajęte. Wybierz coś innego.");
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
                return picked.isEmpty() ? null : new ArrayList<>(picked);
            }
            case "single", "select", "color":
                return option(q, raw);
            case "scale": {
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
                String value = limited(raw, type.equals("long") ? 5000 : 500);
                if (value.isEmpty()) return null;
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
