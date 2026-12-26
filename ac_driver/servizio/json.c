/*
 * ac_driver/servizio/json.c
 * =========================
 * Costruttore di testo JSON a tetto fisso: ogni stringa viene resa sicura (virgolette, barre,
 * caratteri di controllo e byte non ASCII come \u00XX). Oltre il tetto segna overflow e smette di scrivere.
 * Funzioni coperte: SPEC D.18, D165.
 */
#include "iyac_servizio.h"

BOOL IyacJsonInit(IYAC_JSON *j, size_t cap)
{
    ZeroMemory(j, sizeof(*j));
    j->data = (char *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, cap + 1);
    if (j->data == NULL) {
        return FALSE;
    }
    j->cap = cap;
    return TRUE;
}

void IyacJsonFree(IYAC_JSON *j)
{
    if (j->data != NULL) {
        SecureZeroMemory(j->data, j->cap + 1);
        HeapFree(GetProcessHeap(), 0, j->data);
    }
    ZeroMemory(j, sizeof(*j));
}

static void IyacJsonPutBytes(IYAC_JSON *j, const char *bytes, size_t count)
{
    if (j->overflow || j->data == NULL) {
        return;
    }
    if (count > j->cap - j->len) {
        j->overflow = TRUE;
        return;
    }
    CopyMemory(j->data + j->len, bytes, count);
    j->len += count;
    j->data[j->len] = '\0';
}

static void IyacJsonPutChar(IYAC_JSON *j, char c)
{
    IyacJsonPutBytes(j, &c, 1);
}

void IyacJsonRaw(IYAC_JSON *j, const char *text)
{
    IyacJsonPutBytes(j, text, strlen(text));
}

static void IyacJsonComma(IYAC_JSON *j)
{
    if (j->len > 0) {
        char last = j->data[j->len - 1];
        if (last != '{' && last != '[' && last != ':') {
            IyacJsonPutChar(j, ',');
        }
    }
}

void IyacJsonItem(IYAC_JSON *j)
{
    IyacJsonComma(j);
}

void IyacJsonKey(IYAC_JSON *j, const char *key)
{
    IyacJsonComma(j);
    IyacJsonStr(j, key, 64);
    IyacJsonPutChar(j, ':');
}

/* Stringa da byte: ASCII stampabile così com'è, tutto il resto come \u00XX (mai byte crudi). */
void IyacJsonStr(IYAC_JSON *j, const char *bytes, size_t maxBytes)
{
    static const char hex[] = "0123456789abcdef";
    size_t i;

    IyacJsonPutChar(j, '"');
    for (i = 0; i < maxBytes && bytes[i] != '\0'; i++) {
        unsigned char c = (unsigned char)bytes[i];
        if (c == '"' || c == '\\') {
            char esc[2] = { '\\', (char)c };
            IyacJsonPutBytes(j, esc, 2);
        } else if (c >= 0x20 && c < 0x7F) {
            IyacJsonPutChar(j, (char)c);
        } else {
            char esc[6] = { '\\', 'u', '0', '0', hex[c >> 4], hex[c & 0xF] };
            IyacJsonPutBytes(j, esc, 6);
        }
    }
    IyacJsonPutChar(j, '"');
}

/* Stringa larga: ogni carattere fuori dall'ASCII stampabile come \uXXXX. */
void IyacJsonStrW(IYAC_JSON *j, const WCHAR *text, size_t maxChars)
{
    static const char hex[] = "0123456789abcdef";
    size_t i;

    IyacJsonPutChar(j, '"');
    for (i = 0; i < maxChars && text[i] != L'\0'; i++) {
        unsigned int c = (unsigned int)text[i];
        if (c == '"' || c == '\\') {
            char esc[2] = { '\\', (char)c };
            IyacJsonPutBytes(j, esc, 2);
        } else if (c >= 0x20 && c < 0x7F) {
            IyacJsonPutChar(j, (char)c);
        } else {
            char esc[6] = { '\\', 'u', hex[(c >> 12) & 0xF], hex[(c >> 8) & 0xF], hex[(c >> 4) & 0xF], hex[c & 0xF] };
            IyacJsonPutBytes(j, esc, 6);
        }
    }
    IyacJsonPutChar(j, '"');
}

void IyacJsonUInt(IYAC_JSON *j, unsigned long long value)
{
    char buf[24];
    int pos = (int)sizeof(buf);
    buf[--pos] = '\0';
    do {
        buf[--pos] = (char)('0' + (value % 10));
        value /= 10;
    } while (value != 0 && pos > 0);
    IyacJsonRaw(j, &buf[pos]);
}

void IyacJsonInt(IYAC_JSON *j, long long value)
{
    if (value < 0) {
        IyacJsonPutChar(j, '-');
        IyacJsonUInt(j, (unsigned long long)(-(value + 1)) + 1ull);
    } else {
        IyacJsonUInt(j, (unsigned long long)value);
    }
}

void IyacJsonBool(IYAC_JSON *j, BOOL value)
{
    IyacJsonRaw(j, value ? "true" : "false");
}

void IyacJsonNull(IYAC_JSON *j)
{
    IyacJsonRaw(j, "null");
}

void IyacHexEncode(const BYTE *bytes, size_t count, char *out)
{
    static const char hex[] = "0123456789abcdef";
    size_t i;
    for (i = 0; i < count; i++) {
        out[2 * i] = hex[bytes[i] >> 4];
        out[2 * i + 1] = hex[bytes[i] & 0xF];
    }
    out[2 * count] = '\0';
}

/* Tutti i byte, anche i blocchi del TPM di qualche KB: a gruppi, il tetto è solo quello del testo. */
void IyacJsonHex(IYAC_JSON *j, const BYTE *bytes, size_t count)
{
    char buf[2 * 64 + 1];
    IyacJsonPutChar(j, '"');
    while (count > 0) {
        size_t n = count > 64 ? 64 : count;
        IyacHexEncode(bytes, n, buf);
        IyacJsonPutBytes(j, buf, 2 * n);
        bytes += n;
        count -= n;
    }
    IyacJsonPutChar(j, '"');
}
