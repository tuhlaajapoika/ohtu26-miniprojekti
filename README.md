# Refmanager

[![CI](https://github.com/tuhlaajapoika/ohtu26-miniprojekti/actions/workflows/main.yml/badge.svg)](https://github.com/tuhlaajapoika/ohtu26-miniprojekti/actions/workflows/main.yml) [![codecov](https://codecov.io/gh/tuhlaajapoika/ohtu26-miniprojekti/graph/badge.svg?token=G6GRBLNY8Y)](https://codecov.io/gh/tuhlaajapoika/ohtu26-miniprojekti) [![Robot](https://github.com/tuhlaajapoika/ohtu26-miniprojekti/actions/workflows/robot-framework.yml/badge.svg)](https://github.com/tuhlaajapoika/ohtu26-miniprojekti/actions/workflows/robot-framework.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/tuhlaajapoika/ohtu26-miniprojekti/blob/main/LICENSE)

[Product backlog](https://docs.google.com/spreadsheets/d/1E46lZ89yBtTZLuqJXB9Jw-JfQkdvF5RsjIRHC4t9CJo)

[Sprint backlog (GitHub Project)](https://github.com/users/tuhlaajapoika/projects/3)

[Definition of Done](#definition-of-done)

---

Miniprojekti, Ohjelmistotuotanto 2026

Yleistä:

- [Ohjeet](https://ohjelmistotuotanto-jyu.github.io/miniprojekti/)
- [Kuvaus](https://ohjelmistotuotanto-jyu.github.io/speksi/)
- [Arvosteluperusteet](https://ohjelmistotuotanto-jyu.github.io/miniprojektin_arvosteluperusteet/)

## Ohjelman toiminnot

Näytä käyttöohjeet komennolla:

```shell
uv run refmanager
# vaihtoehtoisesti
uv run refmanager --help

# tai virtuaaliympäristöä käyttäen
source .venv/bin/activate
refmanager
refmanager --help
```

### Tagit

Viitteeseen voi lisätä tageja uutta viitettä luodessa:

```shell
uv run refmanager new --tag koodi ohjelmointi
```

Jos `--tag`-vipua ei anna, ohjelma kysyy tagit lomakkeella (erota pilkulla). Tagit näkyvät listauksessa viitteen perässä.

Kaikki käytössä olevat tagit ja niiden viitemäärät näkee komennolla:

```shell
uv run refmanager tags
```

### Viitteiden listaus ja suodatus

Listausta voi rajata hakuehdoilla:

```shell
uv run refmanager list --author martin
uv run refmanager list --year 2008
uv run refmanager list --title "clean code"
uv run refmanager list --publication prentice
uv run refmanager list --tag ketterä
```

| Valinta         | Lyhyt | Hakee                                                       |
| --------------- | ----- | ----------------------------------------------------------- |
| `--author`      | `-a`  | tekijän nimestä                                             |
| `--year`        | `-y`  | julkaisuvuoden (tarkka vuosi)                               |
| `--title`       | `-T`  | otsikosta                                                   |
| `--publication` | `-p`  | lehdestä, kustantajasta, konferenssista tai oppilaitoksesta |
| `--tag`         | `-t`  | tageista (koko tagi)                                        |

- Haku ei välitä isoista ja pienistä kirjaimista, ja osa sanasta riittää (paitsi tageissa).
- Hakuehtoja voi yhdistää. Silloin näytetään viitteet, jotka täyttävät kaikki ehdot:

```shell
uv run refmanager list -a beck -y 1999
# Viitteet, joissa esiintyy tagi "ketterä", "ohjelmointi" tai molemmat
uv run refmanager list --tag ketterä ohjelmointi
```

Kaikki valinnat näkyvät komennolla `uv run refmanager list --help`.

### Vienti BibTex-tiedostoon

Viitteiden vienti tapahtuu antamalla `refmanager`:lle komento `export`.

Mikäli `venv`-ympäristö ei ole aktivoitu, lisää `uv run` esimerkkien alkuun.

```shell
# Vie tiedostoon kaikki viitteet
uv run refmanager export

# tai .venv ympäristössä
source .venv/bin/activate
refmanager export
```

Viitteitä voidaan rajata `-t, --tag` -vivulla, joka valitsee vietäväksi ne viitteet, jotka sisältävät annetun tunnisteen. Tunnisteita voi antaa useampia.

```shell
# Vie tiedostoon kaikki viitteet, joissa on tunniste: ketterä
refmanager export -t ketterä
refmanager export --tag ketterä

# Vie tiedostoon kaikki viitteet, joissa esiintyy tunniste "sample", "introduction" tai molemmat.
refmanager export --tag sample introduction
```

Näytä ohjeet ja valinnat

```shell
uv run refmanager export --help
# tai
refmanager export --help
```

## Ohjelman julkaisun asennus

**Python 3.14 tai uudempi tarvitaan.** `uv` on valinnainen: ohjelman voi asentaa myös `pip`:llä suoraan ladatusta tiedostosta ja `pip` hakee tarvittavat riippuvuudet.

Lataa GitHub Releases -osiosta joko `.whl`- tai `.tar.gz`-tiedosto.

### Asennus `uv`:llä

```shell
# Käyttäen wheel tiedostoa:
uv tool install ./refmanager-*.whl
# Tai source distribution -tiedostoa:
uv tool install ./refmanager-*.tar.gz
```

Näytä ohjelman toiminnot komennolla `refmanager` tai `refmanager --help`.

### Asennus `pip`:llä

`pip`:llä asennusta varten luo ja aktivoi ensin virtuaaliympäristö. Suorita sitten ladatun tiedoston mukainen asennuskomento:

```shell
python3.14 -m venv .venv
source .venv/bin/activate
# Käyttäen wheel tiedostoa:
python -m pip install ./refmanager-*.whl
# Tai source distribution -tiedostoa:
python -m pip install ./refmanager-*.tar.gz
```

Näytä ohjelman toiminnot komennolla `refmanager` tai `refmanager --help`.

---

GitHubin tarjoama `Source code` -arkisto on repositorion lähdekoodipaketti, ei sama asia kuin `.tar.gz`-source distribution. Pura arkisto ja siirry kansioon, jossa `pyproject.toml` sijaitsee. Asenna sovellus joko `uv`:llä tai aktivoidussa virtuaaliympäristössä `pip`:llä:

```shell
uv tool install .
# Tai virtuaaliympäristössä pip:llä
python -m pip install .
```

Näytä ohjelman toiminnot komennolla `refmanager` tai `refmanager --help`.

## Ohjelman poisto

Ohjelman poisto:

```shell
# uv:llä
uv tool uninstall refmanager

# pip:llä virtuaaliympäristössä
python -m pip uninstall refmanager
```

## Development

Kloonaa repositorio ja suorita `uv sync`. Ohjelma voidaan suorittaa komentoriviltä:

```shell
uv run refmanager
# tai venv-ympäristössä
refmanager
```

[Muita muistiinpanoja](/docs/development-notes.md)

### Definition of Done

User story on valmis, kun:

- Storyn hyväksymiskriteerit täyttyvät
  - Sprintistä 2 alkaen hyväksymiskriteerit on kirjattu Robot Framework -testeiksi ja testit menevät läpi
- Toteutettu koodi on yksikkötestattu ja testikattavuus on kohtuullinen (tavoite yli 70 %)
- Kaikki testit menevät läpi GitHub Actionsissa ja asiakas voi seurata tilannetta CI-palvelusta
- Koodi on yhdistetty main-haaraan, eikä main ole rikki
- Koodi noudattaa projektin Pylint-sääntöjä
- Koodi on luettavaa: muuttujat, funktiot ja luokat on nimetty kuvaavasti, ja koodi noudattaa sovittua kerrosarkkitehtuuria
- Vähintään yksi toinen ryhmäläinen on katselmoinut muutoksen (pull request)
- Storyn taskit on merkitty sprint backlogissa valmiiksi
- README ja käyttöohje on päivitetty, jos toiminnallisuus muuttaa sovelluksen käyttöä

### Loppuraportti

[Miniprojektin loppuraportti](raportti.md)
