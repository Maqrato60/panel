package pl.formularze;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyFactory;
import java.security.MessageDigest;
import java.security.PublicKey;
import java.security.SecureRandom;
import java.security.Signature;
import java.security.spec.X509EncodedKeySpec;
import java.util.Arrays;
import java.util.Base64;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Logowanie odciskiem palca, twarzą albo PIN-em urządzenia (WebAuthn). Klucz prywatny nie opuszcza telefonu ani komputera,
 * a podpis obejmuje adres strony, więc fałszywa strona nic z niego nie ma.
 */
final class Passkeys {
    private static final long CHALLENGE_LIFE = 5 * 60_000;
    private static final SecureRandom RANDOM = new SecureRandom();

    private final String origin;
    final String host;
    /** Wyzwanie jest podpisane i ma w sobie termin, więc serwer nie musi go pamiętać i nikt nie wypchnie cudzego z pamięci. */
    private final byte[] secret = new byte[32];
    /** Wyzwania, którymi już się zalogowano, do końca ich ważności. */
    private final Map<String, Long> used = new HashMap<>();

    /** origin: adres strony. Przeglądarki pozwalają na klucze dostępu tylko przy HTTPS i na localhost. */
    Passkeys(String origin) {
        RANDOM.nextBytes(secret);
        this.origin = origin.toLowerCase();
        String rest = this.origin.replaceFirst("^https?://", "").replaceFirst(":\\d+$", "");
        boolean allowed = (this.origin.startsWith("https://") || rest.equals("localhost")) && !rest.matches("[0-9.]+");
        this.host = allowed ? rest : null;
    }

    boolean possible() { return host != null; }

    String challenge(String purpose) {
        byte[] body = new byte[24];
        RANDOM.nextBytes(body);
        ByteBuffer.wrap(body).putLong(16, System.currentTimeMillis() + CHALLENGE_LIFE);
        byte[] all = Arrays.copyOf(body, 56);
        System.arraycopy(sign(body, purpose), 0, all, 24, 32);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(all);
    }

    private boolean isMine(String challenge, String purpose) {
        byte[] all = Base64.getUrlDecoder().decode(challenge);
        if (all.length != 56) return false;
        byte[] body = Arrays.copyOf(all, 24);
        return MessageDigest.isEqual(sign(body, purpose), Arrays.copyOfRange(all, 24, 56)) && ByteBuffer.wrap(body).getLong(16) >= System.currentTimeMillis();
    }

    private byte[] sign(byte[] body, String purpose) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret, "HmacSHA256"));
            mac.update(body);
            return mac.doFinal(purpose.getBytes(StandardCharsets.UTF_8));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Każde wyzwanie działa raz. Zapamiętuje tylko te z dobrym podpisem klucza, więc obcy nie zapełni tej listy. */
    private synchronized boolean firstUse(byte[] client) {
        long now = System.currentTimeMillis();
        used.values().removeIf(until -> until < now);
        return used.putIfAbsent(Base64.getEncoder().encodeToString(Auth.sha256(client)), now + CHALLENGE_LIFE) == null;
    }

    /** Nowy klucz od osoby już zalogowanej. Zwraca wpis do zapisania albo null, gdy odpowiedź przeglądarki jest niepoprawna. */
    Map<String, Object> register(Map<String, Object> in, String purpose) {
        try {
            byte[] auth = bytes(in, "authData");
            if (!clientMatches(bytes(in, "client"), "webauthn.create", purpose) || !authMatches(auth)) return null;
            byte[] id = bytes(in, "id");
            // Za 37 bajtami nagłówka: 16 bajtów modelu, 2 bajty długości numeru i sam numer klucza.
            if ((auth[32] & 0x40) == 0 || auth.length < 55 + id.length || id.length == 0 || id.length > 1023) return null;
            if (((auth[53] & 0xff) << 8 | auth[54] & 0xff) != id.length || !Arrays.equals(Arrays.copyOfRange(auth, 55, 55 + id.length), id)) return null;
            if (!(in.get("alg") instanceof Long alg)) return null;
            publicKey(bytes(in, "key"), alg);
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("id", in.get("id"));
            out.put("key", in.get("key"));
            out.put("alg", alg);
            out.put("count", count(auth));
            return out;
        } catch (GeneralSecurityException | IllegalArgumentException | Json.BadJson e) {
            return null;
        }
    }

    /** Sprawdza podpis jednym z zapisanych kluczy. Zwraca ten klucz z nowym licznikiem albo null. */
    Map<String, Object> verify(Map<String, Object> in, List<Map<String, Object>> saved, String purpose) {
        try {
            byte[] client = bytes(in, "client");
            byte[] auth = bytes(in, "authData");
            if (!clientMatches(client, "webauthn.get", purpose) || !authMatches(auth)) return null;
            for (Map<String, Object> key : saved) {
                if (!key.get("id").equals(in.get("id"))) continue;
                long alg = (Long) key.get("alg");
                Signature s = Signature.getInstance(alg == -7 ? "SHA256withECDSA" : "SHA256withRSA");
                s.initVerify(publicKey(bytes(key, "key"), alg));
                s.update(auth);
                s.update(Auth.sha256(client));
                if (!s.verify(bytes(in, "signature")) || !firstUse(client)) return null;
                // Licznik, który się cofa, oznacza skopiowany klucz. Zero znaczy, że urządzenie go nie prowadzi.
                long before = (Long) key.get("count");
                long now = count(auth);
                if ((before > 0 || now > 0) && now <= before) return null;
                key.put("count", now);
                return key;
            }
            return null;
        } catch (GeneralSecurityException | IllegalArgumentException | Json.BadJson e) {
            return null;
        }
    }

    private boolean clientMatches(byte[] client, String type, String purpose) {
        Map<String, Object> data = Json.parseObject(new String(client, StandardCharsets.UTF_8));
        return data.get("challenge") instanceof String c && isMine(c, purpose) && type.equals(data.get("type")) && origin.equals(data.get("origin"))
                && !Boolean.TRUE.equals(data.get("crossOrigin"));
    }

    /** Ten sam adres strony oraz potwierdzona obecność i tożsamość osoby (odcisk, twarz albo PIN). */
    private boolean authMatches(byte[] auth) {
        return host != null && auth.length >= 37 && (auth[32] & 0x05) == 0x05
                && MessageDigest.isEqual(Arrays.copyOf(auth, 32), Auth.sha256(host.getBytes(StandardCharsets.UTF_8)));
    }

    private static long count(byte[] auth) {
        return (auth[33] & 0xffL) << 24 | (auth[34] & 0xffL) << 16 | (auth[35] & 0xffL) << 8 | auth[36] & 0xffL;
    }

    private static PublicKey publicKey(byte[] der, long alg) throws GeneralSecurityException {
        if (alg != -7 && alg != -257) throw new GeneralSecurityException("Nieobsługiwany rodzaj klucza");
        return KeyFactory.getInstance(alg == -7 ? "EC" : "RSA").generatePublic(new X509EncodedKeySpec(der));
    }

    private static byte[] bytes(Map<String, Object> in, String name) {
        if (!(in.get(name) instanceof String s)) throw new IllegalArgumentException(name);
        return Base64.getUrlDecoder().decode(s);
    }
}
