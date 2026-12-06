import random
from flask import Flask, render_template, request, jsonify, session
import uuid

DLUGOSC_KODU = 4
MIN_CYFRA = 1
MAX_CYFRA = 12
LICZBA_PROB = 10
POWTORZENIA = True

ZIELONY = "zielony"
ZOLTY = "zolty"
CZERWONY = "czerwony"


class BlednaProba(ValueError):
    pass


def losuj_kod():
    cyfry = list(range(MIN_CYFRA, MAX_CYFRA + 1))

    if POWTORZENIA:
        return [random.choice(cyfry) for _ in range(DLUGOSC_KODU)]

    if DLUGOSC_KODU > len(cyfry):
        raise ValueError("Za mało cyfr, żeby wylosować kod bez powtórzeń.")
    return random.sample(cyfry, DLUGOSC_KODU)


def sprawdz_probe(proba):
    if not isinstance(proba, (list, tuple)):
        raise BlednaProba("Próba musi być listą cyfr.")

    if len(proba) != DLUGOSC_KODU:
        raise BlednaProba(f"Kod musi mieć dokładnie {DLUGOSC_KODU} cyfry.")

    wynik = []
    for numer, wartosc in enumerate(proba, start=1):
        tekst = str(wartosc).strip()
        if not tekst.isdigit():
            raise BlednaProba(f"Pole {numer}: '{wartosc}' nie jest liczbą.")

        cyfra = int(tekst)
        if not MIN_CYFRA <= cyfra <= MAX_CYFRA:
            raise BlednaProba(
                f"Pole {numer}: liczba musi być od {MIN_CYFRA} do {MAX_CYFRA}."
            )
        wynik.append(cyfra)

    return wynik


def ocen_probe(kod, proba):
    podpowiedzi = [CZERWONY] * len(kod)
    pozostale = {}

    for i in range(len(kod)):
        if proba[i] == kod[i]:
            podpowiedzi[i] = ZIELONY
        else:
            pozostale[kod[i]] = pozostale.get(kod[i], 0) + 1

    for i in range(len(kod)):
        if podpowiedzi[i] == ZIELONY:
            continue
        if pozostale.get(proba[i], 0) > 0:
            podpowiedzi[i] = ZOLTY
            pozostale[proba[i]] -= 1

    return podpowiedzi


class Gra:
    def __init__(self, kod=None):
        self.kod = list(kod) if kod is not None else losuj_kod()
        self.historia = []
        self.wygrana = False

    @property
    def pozostale_proby(self):
        return LICZBA_PROB - len(self.historia)

    @property
    def koniec(self):
        return self.wygrana or self.pozostale_proby <= 0

    def zgadnij(self, proba):
        if self.koniec:
            raise BlednaProba("Gra jest już zakończona.")

        proba = sprawdz_probe(proba)
        podpowiedzi = ocen_probe(self.kod, proba)

        self.historia.append({"proba": proba, "podpowiedzi": podpowiedzi})
        if podpowiedzi == [ZIELONY] * DLUGOSC_KODU:
            self.wygrana = True

        return self.stan()

    def stan(self):
        return {
            "podpowiedzi": self.historia[-1]["podpowiedzi"] if self.historia else [],
            "historia": self.historia,
            "pozostale_proby": self.pozostale_proby,
            "wygrana": self.wygrana,
            "koniec": self.koniec,
            "kod": self.kod if self.koniec else None,
        }

    @staticmethod
    def zasady():
        return {
            "dlugosc_kodu": DLUGOSC_KODU,
            "min_cyfra": MIN_CYFRA,
            "max_cyfra": MAX_CYFRA,
            "liczba_prob": LICZBA_PROB,
            "powtorzenia": POWTORZENIA,
        }

app = Flask(__name__)
app.secret_key = "mastermind-test"

gry = {}


def pobierz_gre():
    game_id = session.get("game_id")

    if game_id not in gry:
        game_id = str(uuid.uuid4())
        session["game_id"] = game_id
        gry[game_id] = Gra()

    return gry[game_id]


@app.route("/")
def strona_glowna():
    pobierz_gre()
    return render_template("index.html")


@app.route("/zgadnij", methods=["POST"])
def zgadnij():
    gra = pobierz_gre()

    dane = request.get_json()
    proba = dane.get("proba")

    try:
        wynik = gra.zgadnij(proba)
        return jsonify(wynik)

    except BlednaProba as blad:
        return jsonify({"blad": str(blad)}), 400


@app.route("/nowa-gra", methods=["POST"])
def nowa_gra():
    game_id = str(uuid.uuid4())

    session["game_id"] = game_id
    gry[game_id] = Gra()

    return jsonify(gry[game_id].stan())


if __name__ == "__main__":
    app.run(debug=True)