package pl.formularze;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Mały czytnik i zapis JSON, żeby program nie potrzebował żadnych bibliotek. */
final class Json {
    static final class BadJson extends RuntimeException {
        BadJson(String message) { super(message); }
    }

    private static final int MAX_DEPTH = 32;
    private final String s;
    private int i;

    private Json(String s) { this.s = s; }

    static Object parse(String text) {
        Json p = new Json(text);
        Object value = p.value(0);
        p.space();
        if (p.i != text.length()) throw new BadJson("Zbędne znaki na końcu");
        return value;
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> parseObject(String text) {
        if (parse(text) instanceof Map<?, ?> m) return (Map<String, Object>) m;
        throw new BadJson("Oczekiwano obiektu");
    }

    private void space() {
        while (i < s.length() && " \t\r\n".indexOf(s.charAt(i)) >= 0) i++;
    }

    private char peek() {
        if (i >= s.length()) throw new BadJson("Urwany JSON");
        return s.charAt(i);
    }

    private void expect(char c) {
        if (peek() != c) throw new BadJson("Oczekiwano '" + c + "' na pozycji " + i);
        i++;
    }

    private Object value(int depth) {
        if (depth > MAX_DEPTH) throw new BadJson("Zbyt głębokie zagnieżdżenie");
        space();
        switch (peek()) {
            case '{': return object(depth);
            case '[': return array(depth);
            case '"': return string();
            case 't': return word("true", true);
            case 'f': return word("false", false);
            case 'n': return word("null", null);
            default: return number();
        }
    }

    private Object word(String word, Object result) {
        if (!s.startsWith(word, i)) throw new BadJson("Nieznane słowo na pozycji " + i);
        i += word.length();
        return result;
    }

    private Map<String, Object> object(int depth) {
        Map<String, Object> out = new LinkedHashMap<>();
        expect('{');
        space();
        if (peek() == '}') { i++; return out; }
        while (true) {
            space();
            String key = string();
            space();
            expect(':');
            out.put(key, value(depth + 1));
            space();
            if (peek() == ',') { i++; continue; }
            expect('}');
            return out;
        }
    }

    private List<Object> array(int depth) {
        List<Object> out = new ArrayList<>();
        expect('[');
        space();
        if (peek() == ']') { i++; return out; }
        while (true) {
            out.add(value(depth + 1));
            space();
            if (peek() == ',') { i++; continue; }
            expect(']');
            return out;
        }
    }

    private String string() {
        expect('"');
        StringBuilder b = new StringBuilder();
        while (true) {
            char c = peek();
            i++;
            if (c == '"') return b.toString();
            if (c < 0x20) throw new BadJson("Znak sterujący w tekście");
            if (c != '\\') { b.append(c); continue; }
            char e = peek();
            i++;
            switch (e) {
                case '"', '\\', '/' -> b.append(e);
                case 'b' -> b.append('\b');
                case 'f' -> b.append('\f');
                case 'n' -> b.append('\n');
                case 'r' -> b.append('\r');
                case 't' -> b.append('\t');
                case 'u' -> {
                    int code = 0;
                    for (int k = 0; k < 4; k++, i++) {
                        int digit = Character.digit(peek(), 16);
                        if (digit < 0) throw new BadJson("Zły zapis \\u");
                        code = code * 16 + digit;
                    }
                    b.append((char) code);
                }
                default -> throw new BadJson("Zły znak po \\");
            }
        }
    }

    private Object number() {
        int start = i;
        while (i < s.length() && "+-0123456789.eE".indexOf(s.charAt(i)) >= 0) i++;
        String raw = s.substring(start, i);
        try {
            if (raw.matches("-?\\d{1,18}")) return Long.parseLong(raw);
            double d = Double.parseDouble(raw);
            if (Double.isInfinite(d)) throw new BadJson("Zbyt duża liczba");
            return d;
        } catch (NumberFormatException ex) {
            throw new BadJson("Zła wartość na pozycji " + start);
        }
    }

    static String write(Object value) {
        StringBuilder b = new StringBuilder();
        write(value, b);
        return b.toString();
    }

    private static void write(Object v, StringBuilder b) {
        if (v == null || v instanceof Number || v instanceof Boolean) {
            b.append(v);
        } else if (v instanceof Map<?, ?> m) {
            b.append('{');
            String sep = "";
            for (Map.Entry<?, ?> e : m.entrySet()) {
                b.append(sep);
                quote(String.valueOf(e.getKey()), b);
                b.append(':');
                write(e.getValue(), b);
                sep = ",";
            }
            b.append('}');
        } else if (v instanceof List<?> l) {
            b.append('[');
            String sep = "";
            for (Object o : l) {
                b.append(sep);
                write(o, b);
                sep = ",";
            }
            b.append(']');
        } else {
            quote(v.toString(), b);
        }
    }

    private static void quote(String s, StringBuilder b) {
        b.append('"');
        for (int k = 0; k < s.length(); k++) {
            char c = s.charAt(k);
            if (c == '"' || c == '\\') b.append('\\').append(c);
            else if (c == '\n') b.append("\\n");
            else if (c < 0x20 || c == 0x2028 || c == 0x2029 || Character.isSurrogate(c)) b.append(String.format("\\u%04x", (int) c));
            else b.append(c);
        }
        b.append('"');
    }
}
