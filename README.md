# Miniprojekti, Ohjelmistotuotanto 2026

[![CI](https://github.com/tuhlaajapoika/ohtu26-miniprojekti/actions/workflows/main.yml/badge.svg)](https://github.com/tuhlaajapoika/ohtu26-miniprojekti/actions/workflows/main.yml) [![codecov](https://codecov.io/gh/tuhlaajapoika/ohtu26-miniprojekti/graph/badge.svg?token=G6GRBLNY8Y)](https://codecov.io/gh/tuhlaajapoika/ohtu26-miniprojekti)

[Product backlog](https://docs.google.com/spreadsheets/d/1E46lZ89yBtTZLuqJXB9Jw-JfQkdvF5RsjIRHC4t9CJo)

[Sprint backlog](https://github.com/users/tuhlaajapoika/projects/3)

[Definition of Done](https://docs.google.com/document/d/1ebvisvEpt2zk7hbKqVMPeQ86dP0BDcBe4Sc46cNuJJg/edit?usp=sharing)

---

Yleistä miniprojektista

- [Ohjeet](https://ohjelmistotuotanto-jyu.github.io/miniprojekti/)
- [Miniprojektin kuvaus](https://ohjelmistotuotanto-jyu.github.io/speksi/)

## Development

Kloonaa repositorio ja suorita `uv sync`. Ohjelma voidaan suorittaa komentoriviltä:

```shell
uv run refmanager
# tai
uv run python3 src/refmanager/index.py
```

tai venv-ympäristössä:

```shell
refmanager
# tai
python3 src/refmanager/index.py
```
### Tagit

Viitteeseen voi lisätä tageja uutta viitettä luodessa:

```shell
uv run refmanager new --tag koodi ohjelmointi
```

Jos `--tag`-argumenttia ei anna, ohjelma kysyy tagit lomakkeella (erota pilkulla).
Tagit näkyvät listauksessa viitteen perässä.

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
