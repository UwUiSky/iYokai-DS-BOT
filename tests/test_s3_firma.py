"""
tests/test_s3_firma.py
======================
La firma AWS SigV4 scritta a mano (D167) contro i vettori di prova ufficiali di AWS (documentazione di Amazon S3 «Signature Calculations
for the Authorization Header» e «Authenticating Requests: Using Query Parameters»).
"""

from datetime import datetime, timezone

from core import s3_firma as F

CHIAVE = "AKIAIOSFODNN7EXAMPLE"
SEGRETO = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
ORA = datetime(2013, 5, 24, 0, 0, 0, tzinfo=timezone.utc)


def test_chiave_di_firma_vettore_iam():
    k = F.chiave_di_firma("wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY", "20150830", "us-east-1", "iam")
    assert k.hex() == "c4afb1cc5771d871763a393e44b703571b55cc28424d1a5e86da6ed3c154a4b9"


def test_get_con_range_vettore_ufficiale():
    intest = {"host": "examplebucket.s3.amazonaws.com", "range": "bytes=0-9", "x-amz-content-sha256": F.SHA_VUOTO, "x-amz-date": "20130524T000000Z"}
    firma, firmate = F.firma("GET", "/test.txt", {}, intest, F.SHA_VUOTO, SEGRETO, "us-east-1", ORA)
    assert firmate == "host;range;x-amz-content-sha256;x-amz-date"
    assert firma == "f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41"


def test_put_oggetto_vettore_ufficiale():
    import hashlib
    corpo = hashlib.sha256(b"Welcome to Amazon S3.").hexdigest()
    assert corpo == "44ce7dd67c959e0d3524ffac1771dfbba87d2b6b4b4e99e42034a8b803f8b072"
    intest = {"date": "Fri, 24 May 2013 00:00:00 GMT", "host": "examplebucket.s3.amazonaws.com", "x-amz-content-sha256": corpo,
              "x-amz-date": "20130524T000000Z", "x-amz-storage-class": "REDUCED_REDUNDANCY"}
    firma, firmate = F.firma("PUT", "/test$file.text", {}, intest, corpo, SEGRETO, "us-east-1", ORA)
    assert firmate == "date;host;x-amz-content-sha256;x-amz-date;x-amz-storage-class"
    assert firma == "98ad721746da40c64f1a55b78f14c238d841ea1380cd77a1b5971af0ece108bd"


def test_elenco_con_query_vettore_ufficiale():
    intest = {"host": "examplebucket.s3.amazonaws.com", "x-amz-content-sha256": F.SHA_VUOTO, "x-amz-date": "20130524T000000Z"}
    firma, _ = F.firma("GET", "/", {"max-keys": "2", "prefix": "J"}, intest, F.SHA_VUOTO, SEGRETO, "us-east-1", ORA)
    assert firma == "34b48302e7b5fa45bde8084f4b7868a86f0a534bc59db6670ed5711ef69dc6f7"


def test_url_firmato_vettore_ufficiale():
    url = F.url_firmato("GET", "https", "examplebucket.s3.amazonaws.com", "/test.txt", CHIAVE, SEGRETO, "us-east-1", ORA, 86400)
    assert url == (
        "https://examplebucket.s3.amazonaws.com/test.txt?X-Amz-Algorithm=AWS4-HMAC-SHA256"
        "&X-Amz-Credential=AKIAIOSFODNN7EXAMPLE%2F20130524%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20130524T000000Z"
        "&X-Amz-Expires=86400&X-Amz-SignedHeaders=host"
        "&X-Amz-Signature=aeeed9bbccd4d02ee5c0109b86d86835f995330da4c265957d157751f604d404")


def test_intestazioni_firmate_portano_authorization():
    h = F.intestazioni_firmate("GET", "examplebucket.s3.amazonaws.com", "/test.txt", {}, CHIAVE, SEGRETO, "us-east-1", ORA, extra={"range": "bytes=0-9"})
    assert h["Authorization"] == (
        "AWS4-HMAC-SHA256 Credential=AKIAIOSFODNN7EXAMPLE/20130524/us-east-1/s3/aws4_request,"
        "SignedHeaders=host;range;x-amz-content-sha256;x-amz-date,"
        "Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41")


def test_url_firmato_lega_le_intestazioni_e_la_scadenza():
    base = dict(metodo="PUT", schema="https", host="s3.example.org", percorso="/b/ac/1.part", chiave=CHIAVE, segreto=SEGRETO, regione="auto", ora=ORA)
    uno = F.url_firmato(**base, scadenza_s=900, firmate={"content-length": "10"})
    due = F.url_firmato(**base, scadenza_s=900, firmate={"content-length": "11"})
    tre = F.url_firmato(**base, scadenza_s=901, firmate={"content-length": "10"})
    assert "X-Amz-SignedHeaders=content-length%3Bhost" in uno
    assert len({uno.rsplit("=", 1)[1], due.rsplit("=", 1)[1], tre.rsplit("=", 1)[1]}) == 3
