package pl.formularze;

import java.io.ByteArrayInputStream;
import java.util.zip.GZIPInputStream;
import java.util.zip.ZipFile;
import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.InputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class AppTest {
    private static final String KEY = "tajnykluczdotestow123";
    private static final String GOOD = "{\"answers\":{\"nick\":\"Zażółć 🚀\",\"kolor\":\"Zielony\",\"sprzet\":\"Komputer\","
            + "\"dni\":[\"Sobota wieczorem\",\"Środa\"],\"poziom\":4,\"rozmowa\":\"Tylko czat w grze\",\"zasady\":[\"Gram według tych zasad\"]}}";

    @TempDir Path dir;
    private App app;
    private final HttpClient http = HttpClient.newHttpClient();

    private Store store() throws Exception {
        try (InputStream in = App.class.getResourceAsStream("/web/among-us.json")) {
            return new Store(dir, Json.parseObject(new String(in.readAllBytes(), StandardCharsets.UTF_8)));
        }
    }

    @BeforeEach void start() throws Exception { app = new App(store(), KEY, "", 0, ""); }

    @AfterEach void stop() { app.stop(); }

    private HttpResponse<String> call(String method, String path, String body, boolean owner) throws Exception {
        HttpRequest.Builder b = HttpRequest.newBuilder(URI.create("http://localhost:" + app.port() + path))
                .method(method, body == null ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofString(body));
        if (body != null) b.header("Content-Type", "application/json");
        if (owner) b.header("Cookie", "klucz=" + KEY);
        return http.send(b.build(), HttpResponse.BodyHandlers.ofString());
    }

    @Test void jsonRoundTrip() {
        String text = "{\"a\":[1,-2.5,true,null,\"\\\"\\n\\\\ ąę\"],\"b\":{}}";
        assertEquals(text, Json.write(Json.parse(text)));
        for (String bad : List.of("", "{", "[1,]", "{\"a\"}", "tru", "\"\\u12G4\"", "1 2", "-", "[".repeat(100))) {
            assertThrows(Json.BadJson.class, () -> Json.parse(bad), bad);
        }
    }

    @Test void strangerCanOnlyFillIn() throws Exception {
        assertEquals(200, call("GET", "/api/forms/among-us", null, false).statusCode());
        assertEquals(200, call("POST", "/api/forms/among-us/responses", GOOD, false).statusCode());
        assertEquals(401, call("GET", "/api/forms", null, false).statusCode());
        assertEquals(401, call("POST", "/api/forms", "{}", false).statusCode());
        assertEquals(401, call("PUT", "/api/forms/among-us", "{}", false).statusCode());
        assertEquals(401, call("DELETE", "/api/forms/among-us", null, false).statusCode());
        assertEquals(401, call("GET", "/api/forms/among-us/responses", null, false).statusCode());
        assertEquals(401, call("DELETE", "/api/forms/among-us/responses/x", null, false).statusCode());
        assertEquals(401, call("POST", "/api/login", "{\"key\":\"zly\"}", false).statusCode());
    }

    @Test void answersSurviveRestartAndCanBeDeleted() throws Exception {
        call("POST", "/api/forms/among-us/responses", GOOD, false);
        List<Object> saved = store().responses("among-us");
        assertEquals(1, saved.size());
        Map<?, ?> response = (Map<?, ?>) saved.get(0);
        assertEquals("Zażółć 🚀", ((Map<?, ?>) response.get("answers")).get("nick"));
        assertEquals(200, call("DELETE", "/api/forms/among-us/responses/" + response.get("id"), null, true).statusCode());
        assertEquals(0, store().responses("among-us").size());
    }

    @Test void badAnswersAreRejected() throws Exception {
        String url = "/api/forms/among-us/responses";
        HttpResponse<String> empty = call("POST", url, "{\"answers\":{}}", false);
        assertEquals(400, empty.statusCode());
        assertTrue(empty.body().contains("\"nick\":\"To pytanie jest wymagane.\""));
        assertEquals(400, call("POST", url, GOOD.replace("Zielony", "Tęczowy"), false).statusCode());
        assertEquals(400, call("POST", url, GOOD.replace(":4", ":9"), false).statusCode());
        assertEquals(400, call("POST", url, GOOD.replace("[\"Sobota wieczorem\",\"Środa\"]", "[\"Wtorek\",\"Środa\"]"), false).statusCode());
        assertEquals(400, call("POST", url, "{\"answers\":", false).statusCode());
        assertEquals(413, call("POST", url, "\"" + "a".repeat(600_000) + "\"", false).statusCode());
    }

    @Test void ownerCreatesClosesAndDeletesForm() throws Exception {
        HttpResponse<String> made = call("POST", "/api/forms", "{\"title\":\"Test\",\"questions\":[{\"id\":\"a\",\"type\":\"date\",\"required\":true}]}", true);
        assertEquals(201, made.statusCode());
        String id = (String) Json.parseObject(made.body()).get("id");
        String url = "/api/forms/" + id;
        assertEquals(400, call("POST", url + "/responses", "{\"answers\":{\"a\":\"2026-02-30\"}}", false).statusCode());
        assertEquals(200, call("POST", url + "/responses", "{\"answers\":{\"a\":\"2026-02-28\"}}", false).statusCode());
        assertEquals(200, call("PUT", url, "{\"title\":\"Test\",\"accepting\":false,\"questions\":[{\"id\":\"a\",\"type\":\"date\"}]}", true).statusCode());
        assertEquals(400, call("POST", url + "/responses", "{\"answers\":{\"a\":\"2026-02-28\"}}", false).statusCode());
        assertEquals(200, call("DELETE", url, null, true).statusCode());
        assertNull(store().get(id));
    }

    @Test void behindHttpsProxy() throws Exception {
        app.stop();
        app = new App(store(), KEY, "127.0.0.1", 0, "https://formularze.example.com");
        HttpResponse<String> login = call("POST", "/api/login", "{\"key\":\"" + KEY + "\"}", false);
        assertTrue(login.headers().firstValue("Set-Cookie").orElse("").endsWith("; Secure"));
        assertTrue(call("GET", "/api/me", null, true).body().contains("https://formularze.example.com"));
        // Limit liczy się osobno dla każdego gościa; początek nagłówka może podrobić gość, więc liczy się tylko koniec.
        for (int k = 0; k < 60; k++) assertEquals(401, loginFrom("9.9.9." + k + ", 203.0.113.1"));
        assertEquals(429, loginFrom("8.8.8.8, 203.0.113.1"));
        assertEquals(401, loginFrom("203.0.113.2"));
    }

    private int loginFrom(String forwarded) throws Exception {
        return http.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + app.port() + "/api/login"))
                .header("Content-Type", "application/json").header("X-Forwarded-For", forwarded)
                .POST(HttpRequest.BodyPublishers.ofString("{\"key\":\"zly\"}")).build(), HttpResponse.BodyHandlers.ofString()).statusCode();
    }

    @Test void retryIsNotCountedTwice() throws Exception {
        String body = GOOD.substring(0, GOOD.length() - 1) + ",\"ticket\":\"abcd1234-x\"}";
        assertEquals(200, call("POST", "/api/forms/among-us/responses", body, false).statusCode());
        assertEquals(200, call("POST", "/api/forms/among-us/responses", body, false).statusCode());
        assertEquals(1, store().responses("among-us").size());
    }

    @Test void damagedFilesDoNotStopTheProgram() throws Exception {
        call("POST", "/api/forms/among-us/responses", GOOD, false);
        Path answers = dir.resolve("odpowiedzi/among-us.jsonl");
        Files.write(answers, new byte[] {'{', '"', (byte) 0xC5}, StandardOpenOption.APPEND);
        Files.copy(dir.resolve("formularze/among-us.json"), dir.resolve("formularze/kopia.json"));
        Files.write(dir.resolve("formularze/zepsuty.json"), new byte[] {(byte) 0xB3, 0});
        Store again = store();
        assertEquals(2, again.list().size());
        assertTrue(again.respond("among-us", (Map<?, ?>) Json.parseObject(GOOD.replace("Zielony", "Czarny")).get("answers"), null, null));
        assertEquals(2, store().responses("among-us").size());
    }

    @Test void choiceWithoutOptionsCanStillBeAnswered() {
        Map<String, Object> form = Rules.cleanForm(Json.parseObject(
                "{\"questions\":[{\"id\":\"a\",\"type\":\"single\",\"required\":true,\"options\":[\"  \"]}]}"));
        assertEquals("Odpowiedź 1", Rules.cleanAnswers(form, Map.of("a", "Odpowiedź 1"), Map.of()).get("a"));
    }

    @Test void colorCanBeTakenOnlyOnce() throws Exception {
        String url = "/api/forms/among-us/responses";
        // Dziesięć osób wysyła ten sam kolor naraz: przechodzi dokładnie jedna.
        List<CompletableFuture<Integer>> all = new ArrayList<>();
        for (int k = 0; k < 10; k++) {
            all.add(CompletableFuture.supplyAsync(() -> {
                try {
                    return call("POST", url, GOOD.replace("Zielony", "Niebieski"), false).statusCode();
                } catch (Exception e) {
                    throw new IllegalStateException(e);
                }
            }));
        }
        assertEquals(1, all.stream().filter(f -> f.join() == 200).count());
        assertEquals(1, store().responses("among-us").size());
        assertTrue(call("GET", "/api/forms/among-us", null, false).body().contains("\"taken\":{\"kolor\":[\"Niebieski\"]}"));
        assertEquals(200, call("POST", url, GOOD, false).statusCode());

        // Usunięcie zgłoszenia zwalnia kolor.
        Map<?, ?> blue = (Map<?, ?>) store().responses("among-us").get(0);
        call("DELETE", url + "/" + blue.get("id"), null, true);
        assertEquals(200, call("POST", url, GOOD.replace("Zielony", "Niebieski"), false).statusCode());
    }

    @Test void olderFormGetsUniqueColorsAndFullListDoesNotBlock() throws Exception {
        Path file = dir.resolve("formularze/among-us.json");
        Files.writeString(file, Files.readString(file).replace("\"unique\":true,", "")
                .replaceAll("\"options\":\\[\"Czerwony\"[^]]*]", "\"options\":[\"Zielony\"]"));
        Store old = store();
        Map<?, ?> green = (Map<?, ?>) Json.parseObject(GOOD).get("answers");
        assertTrue(old.respond("among-us", green, null, null));
        assertThrows(Rules.Invalid.class, () -> old.respond("among-us", green, null, null));
        Map<Object, Object> noColor = new HashMap<>(green);
        noColor.remove("kolor");
        assertTrue(old.respond("among-us", noColor, null, null));
    }

    private void settings(String json) throws Exception {
        Map<String, Object> form = Json.parseObject(call("GET", "/api/forms/among-us", null, true).body());
        form.putAll(Json.parseObject(json));
        assertEquals(200, call("PUT", "/api/forms/among-us", Json.write(form), true).statusCode());
    }

    @Test void limitHoldsWhenEveryoneSendsAtOnce() throws Exception {
        String url = "/api/forms/among-us/responses";
        settings("{\"limit\":3}");
        List<String> colors = List.of("Czerwony", "Niebieski", "Zielony", "Żółty", "Czarny", "Biały", "Fioletowy", "Brązowy");
        List<CompletableFuture<Integer>> all = new ArrayList<>();
        for (String color : colors) {
            all.add(CompletableFuture.supplyAsync(() -> {
                try {
                    return call("POST", url, GOOD.replace("Zielony", color), false).statusCode();
                } catch (Exception e) {
                    throw new IllegalStateException(e);
                }
            }));
        }
        assertEquals(3, all.stream().filter(f -> f.join() == 200).count());
        Map<String, Object> form = Json.parseObject(call("GET", "/api/forms/among-us", null, false).body());
        assertEquals("full", form.get("state"));
        assertEquals(0L, form.get("left"));
    }

    @Test void lastSeatRetryStillSucceeds() throws Exception {
        settings("{\"limit\":1}");
        String body = GOOD.substring(0, GOOD.length() - 1) + ",\"ticket\":\"abcd1234-x\"}";
        assertEquals(200, call("POST", "/api/forms/among-us/responses", body, false).statusCode());
        assertEquals(200, call("POST", "/api/forms/among-us/responses", body, false).statusCode());
    }

    @Test void deadlineClosesForm() throws Exception {
        settings("{\"closes\":\"2020-01-01T10:00:00.000Z\"}");
        HttpResponse<String> late = call("POST", "/api/forms/among-us/responses", GOOD, false);
        assertEquals(400, late.statusCode());
        assertTrue(late.body().contains("Termin"));
        settings("{\"closes\":\"2999-01-01T10:00:00.000Z\"}");
        assertEquals(200, call("POST", "/api/forms/among-us/responses", GOOD, false).statusCode());
        assertEquals(400, call("PUT", "/api/forms/among-us", "{\"closes\":\"jutro\"}", true).statusCode());
    }

    @Test void crewListIsOffByDefaultAndShowsOnlyNickAndColor() throws Exception {
        call("POST", "/api/forms/among-us/responses", GOOD, false);
        assertTrue(!call("GET", "/api/forms/among-us", null, false).body().contains("Zażółć"));
        settings("{\"crew\":\"nick\"}");
        String body = call("GET", "/api/forms/among-us", null, false).body();
        assertEquals("[{\"name\":\"Zażółć 🚀\",\"color\":\"Zielony\"}]", Json.write(Json.parseObject(body).get("people")).replace("\\ud83d\\ude80", "🚀"));
        assertTrue(!body.contains("Środa"));
        // Po usunięciu pytania o nick lista znika, zamiast pokazać inną krótką odpowiedź.
        settings("{\"questions\":[{\"id\":\"telefon\",\"type\":\"short\"}]}");
        assertTrue(!call("GET", "/api/forms/among-us", null, false).body().contains("people"));
    }

    private HttpResponse<String> signUp(String color, String ticket) throws Exception {
        String body = GOOD.replace("Zielony", color);
        return call("POST", "/api/forms/among-us/responses", body.substring(0, body.length() - 1) + ",\"ticket\":\"" + ticket + "\"}", false);
    }

    private HttpResponse<String> withTicket(String action, String ticket) throws Exception {
        return call("POST", "/api/forms/among-us/" + action, "{\"ticket\":\"" + ticket + "\",\"tickets\":[\"" + ticket + "\"]}", false);
    }

    @Test void reserveMovesUpWhenSomeoneWithdraws() throws Exception {
        settings("{\"limit\":1,\"reserve\":true,\"message\":\"Kod ABCDEF\",\"event\":\"2999-01-01T19:00:00.000Z\"}");
        assertEquals(200, signUp("Zielony", "bilet-pierwszy").statusCode());
        assertEquals(200, signUp("Czarny", "bilet-drugi").statusCode());

        assertTrue(withTicket("mine", "bilet-pierwszy").body().contains("Kod ABCDEF"));
        String second = withTicket("mine", "bilet-drugi").body();
        assertTrue(second.contains("\"reserve\":true") && second.contains("\"queue\":1") && !second.contains("ABCDEF"));

        assertEquals(404, withTicket("withdraw", "bilet-cudzy").statusCode());
        assertEquals(404, call("POST", "/api/forms/among-us/withdraw", "{}", false).statusCode());
        assertEquals(200, withTicket("withdraw", "bilet-pierwszy").statusCode());
        assertEquals("[]", withTicket("mine", "bilet-pierwszy").body());
        assertEquals(404, call("POST", "/api/forms/among-us/cokolwiek", "{}", false).statusCode());
        assertTrue(withTicket("mine", "bilet-drugi").body().contains("Kod ABCDEF"));
    }

    @Test void loweringTheLimitKeepsPlacesWithoutReserveList() throws Exception {
        assertEquals(200, signUp("Zielony", "bilet-pierwszy").statusCode());
        assertEquals(200, signUp("Czarny", "bilet-drugi").statusCode());
        settings("{\"limit\":1,\"message\":\"Kod ABCDEF\"}");
        assertTrue(withTicket("mine", "bilet-drugi").body().contains("Kod ABCDEF"));
        // Kto zapisał się na rezerwę, czeka na niej także po wyłączeniu listy rezerwowej.
        settings("{\"limit\":2,\"reserve\":true}");
        assertEquals(200, signUp("Żółty", "bilet-trzeci").statusCode());
        settings("{\"reserve\":false,\"message\":\"Kod ABCDEF\"}");
        String third = withTicket("mine", "bilet-trzeci").body();
        assertTrue(third.contains("\"queue\":1") && !third.contains("ABCDEF"));
    }

    private HttpResponse<String> edit(String color, String ticket) throws Exception {
        String body = GOOD.replace("Zielony", color);
        return call("POST", "/api/forms/among-us/edit", body.substring(0, body.length() - 1) + ",\"ticket\":\"" + ticket + "\"}", false);
    }

    @Test void ownAnswersCanBeCorrected() throws Exception {
        signUp("Zielony", "bilet-pierwszy");
        signUp("Czarny", "bilet-drugi");
        assertEquals(200, edit("Zielony", "bilet-pierwszy").statusCode());
        assertEquals(400, edit("Czarny", "bilet-pierwszy").statusCode());
        assertEquals(200, edit("Biały", "bilet-pierwszy").statusCode());
        assertEquals(404, edit("Biały", "bilet-cudzy").statusCode());
        String mine = withTicket("mine", "bilet-pierwszy").body();
        assertTrue(mine.contains("Biały") && mine.contains("\"place\":1"));
        settings("{\"accepting\":false}");
        assertEquals(400, edit("Zielony", "bilet-pierwszy").statusCode());
    }

    @Test void passwordAndOpeningDateGuardTheForm() throws Exception {
        settings("{\"password\":\"kapsuła\"}");
        String seen = call("GET", "/api/forms/among-us", null, false).body();
        assertTrue(seen.contains("\"locked\":true") && !seen.contains("kapsuła"));
        assertTrue(signUp("Zielony", "bilet-pierwszy").body().contains("_haslo"));
        String body = GOOD.substring(0, GOOD.length() - 1);
        assertEquals(200, call("POST", "/api/forms/among-us/responses", body + ",\"password\":\" kapsuła \"}", false).statusCode());
        settings("{\"password\":\"\",\"opens\":\"2999-01-01T19:00:00.000Z\"}");
        assertTrue(call("GET", "/api/forms/among-us", null, false).body().contains("\"soon\""));
        assertEquals(400, signUp("Czarny", "bilet-drugi").statusCode());
    }

    @Test void organizerMarksAndClearsResponses() throws Exception {
        signUp("Zielony", "bilet-pierwszy");
        String id = (String) ((Map<?, ?>) store().responses("among-us").get(0)).get("id");
        String path = "/api/forms/among-us/responses";
        assertEquals(401, call("PUT", path + "/" + id, "{\"here\":true}", false).statusCode());
        assertEquals(200, call("PUT", path + "/" + id, "{\"here\":true,\"note\":\"Spóźni się\"}", true).statusCode());
        assertTrue(call("GET", path, null, true).body().contains("Spóźni się"));
        assertTrue(!withTicket("mine", "bilet-pierwszy").body().contains("Spóźni się"));
        assertEquals(401, call("DELETE", path, null, false).statusCode());
        assertEquals(200, call("DELETE", path, null, true).statusCode());
        assertEquals("[]", call("GET", path, null, true).body());
    }

    @Test void newQuestionTypesAreChecked() {
        Map<String, Object> form = Rules.cleanForm(Json.parseObject("{\"questions\":["
                + "{\"id\":\"g\",\"type\":\"stars\",\"max\":5},{\"id\":\"e\",\"type\":\"email\"},"
                + "{\"id\":\"m\",\"type\":\"multi\",\"options\":[\"A\",\"B\",\"C\"],\"pickMin\":2,\"pickMax\":2,\"cap\":1},"
                + "{\"id\":\"r\",\"type\":\"rank\",\"options\":[\"X\",\"Y\"]},{\"id\":\"k\",\"type\":\"short\",\"maxLength\":3},"
                + "{\"id\":\"s\",\"type\":\"page\",\"when\":{\"id\":\"m\",\"value\":\"C\"}},{\"id\":\"z\",\"type\":\"short\",\"required\":true}]}"));
        Map<String, Object> good = Map.of("g", 5L, "e", "ala@example.com", "m", List.of("A", "B"), "r", List.of("Y", "X"), "k", "abc");
        assertEquals(good, Rules.cleanAnswers(form, good, Map.of()));
        for (Map<String, Object> bad : List.<Map<String, Object>>of(Map.of("g", 6L), Map.of("e", "ala@"), Map.of("m", List.of("A")),
                Map.of("m", List.of("A", "B", "C"), "z", "x"), Map.of("r", List.of("Q")), Map.of("k", "abcd"), Map.of("m", List.of("A", "C")))) {
            assertThrows(Rules.Invalid.class, () -> Rules.cleanAnswers(form, bad, Map.of()));
        }
        assertThrows(Rules.Invalid.class, () -> Rules.cleanAnswers(form, Map.of("m", List.of("A", "B")), Map.of("m", List.of("B"))));
        assertEquals(Map.of("m", List.of("A")), Rules.cleanAnswers(form, Map.of("m", List.of("A")), Map.of("m", List.of("B", "C"))));
    }

    @Test void messageIsHiddenFromStrangers() throws Exception {
        settings("{\"message\":\"Kod ABCDEF\"}");
        assertTrue(!call("GET", "/api/forms/among-us", null, false).body().contains("ABCDEF"));
        assertTrue(call("GET", "/api/forms/among-us", null, true).body().contains("ABCDEF"));
    }

    @Test void conditionalNumberAndTextQuestions() {
        Map<String, Object> form = Rules.cleanForm(Json.parseObject("{\"questions\":["
                + "{\"id\":\"t\",\"type\":\"info\",\"title\":\"Witaj\",\"required\":true},"
                + "{\"id\":\"a\",\"type\":\"single\",\"options\":[\"Tak\",\"Nie\"]},"
                + "{\"id\":\"b\",\"type\":\"number\",\"required\":true,\"min\":1,\"max\":5,\"when\":{\"id\":\"a\",\"value\":\"Tak\"}},"
                + "{\"id\":\"c\",\"type\":\"short\",\"when\":{\"id\":\"d\",\"value\":\"x\"}}]}"));
        assertTrue(!Json.write(form).contains("\"d\""));
        assertEquals(Map.of("a", "Nie"), Rules.cleanAnswers(form, Map.of("a", "Nie", "b", 3L, "t", "x"), Map.of()));
        assertEquals(2.5, Rules.cleanAnswers(form, Map.of("a", "Tak", "b", 2.5), Map.of()).get("b"));
        assertThrows(Rules.Invalid.class, () -> Rules.cleanAnswers(form, Map.of("a", "Tak"), Map.of()));
        assertThrows(Rules.Invalid.class, () -> Rules.cleanAnswers(form, Map.of("a", "Tak", "b", 9L), Map.of()));
        assertThrows(Rules.Invalid.class, () -> Rules.cleanAnswers(form, Map.of("a", "Tak", "b", "3"), Map.of()));
        Map<String, Object> swapped = Rules.cleanForm(Json.parseObject("{\"questions\":[{\"id\":\"n\",\"type\":\"number\",\"min\":10,\"max\":5}]}"));
        assertEquals(Map.of("n", 7L), Rules.cleanAnswers(swapped, Map.of("n", 7L), Map.of()));
    }

    @Test void pageFilesAreCompressedAndNotSentTwice() throws Exception {
        HttpClient http = HttpClient.newHttpClient();
        URI uri = URI.create("http://localhost:" + app.port() + "/style.css");
        HttpResponse<byte[]> plain = http.send(HttpRequest.newBuilder(uri).build(), HttpResponse.BodyHandlers.ofByteArray());
        HttpResponse<byte[]> packed = http.send(HttpRequest.newBuilder(uri).header("Accept-Encoding", "gzip, br").build(), HttpResponse.BodyHandlers.ofByteArray());
        assertEquals("gzip", packed.headers().firstValue("Content-Encoding").orElse(""));
        assertTrue(packed.body().length < plain.body().length / 2);
        assertArrayEquals(plain.body(), new GZIPInputStream(new ByteArrayInputStream(packed.body())).readAllBytes());
        String tag = plain.headers().firstValue("ETag").orElseThrow();
        HttpResponse<byte[]> again = http.send(HttpRequest.newBuilder(uri).header("If-None-Match", tag).build(), HttpResponse.BodyHandlers.ofByteArray());
        assertEquals(304, again.statusCode());
    }

    @Test void newVersionKeepsCopyOfData(@TempDir Path data) throws Exception {
        assertNull(Backup.beforeUpdate(data, "1"));
        new Store(data, Json.parseObject("{\"id\":\"abc\",\"title\":\"T\",\"questions\":[]}"));
        Files.writeString(data.resolve("klucz.txt"), "tajny");
        assertNull(Backup.beforeUpdate(data, "1"));
        Path copy = Backup.beforeUpdate(data, "2");
        try (ZipFile zip = new ZipFile(copy.toFile())) {
            assertNotNull(zip.getEntry("formularze/abc.json"));
            assertNull(zip.getEntry("klucz.txt"));
        }
        assertNull(Backup.beforeUpdate(data, "2"));
        for (int k = 0; k < 8; k++) Files.writeString(data.resolve("kopie/2020-01-0" + (k + 1) + "_00-00-00.zip"), "");
        Backup.beforeUpdate(data, "3");
        try (var files = Files.list(data.resolve("kopie"))) { assertEquals(5, files.count()); }
    }

    @Test void onlyPublicFilesAreServed() throws Exception {
        assertEquals(200, call("GET", "/", null, false).statusCode());
        assertEquals(200, call("GET", "/silnik.wasm", null, false).statusCode());
        assertEquals(404, call("GET", "/../pl/formularze/App.class", null, false).statusCode());
        assertEquals(404, call("GET", "/%2e%2e/dane/klucz.txt", null, false).statusCode());
    }
}
