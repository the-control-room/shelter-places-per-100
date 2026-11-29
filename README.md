# Shelter places per 100 people

The calculation behind The Control Room's video on civil-defence shelter counts: [If Your Phone Says "Seek Immediate Shelter", Do You Have One?](https://youtu.be/piyAxB9_dr4) (public from 30 November 2026, 18:00 Istanbul time).

It does one thing. It takes the number of shelter places a government publishes, divides it by the country's population for the same year, and prints the result with the document and page each number comes from. It estimates nothing and fills no gaps: a country without an official count is not in the table.

## Result (run of 29 November 2026)

```
Places in shelters, as counted by the state
  country          year        places    population  per 100
  Switzerland      2022     9,300,000     8,777,088      106
  Finland          2022     4,790,426     5,556,106       86
  Sweden           2026     7,000,000    10,596,620       66
  Denmark          2024     3,680,747     5,976,992       62
  Norway           2026     2,500,000     5,610,870       45
  Poland           2022     1,428,369    36,821,749     3.88
  Germany          2026       477,273    83,491,249     0.57

South Korea, capacity listed in the government's open shelter file (our sum)
  country          year        places    population  per 100
  South Korea      2026   144,680,934    51,684,564      280
  South Korea      2026        31,396    51,684,564     0.06

A wider count the same state also publishes
  country          year        places    population  per 100
  Poland           2022    49,241,916    36,821,749      134

United States, fallout spaces identified in existing buildings
  country          year        places    population  per 100
  United States    1977   230,000,000   220,239,000      104
  United States    1970   194,774,000   205,052,000       95
  United States    1970   103,414,000   205,052,000       50

3 rows state their own percentage; all 3 match our division.
Population: World Bank SP.POP.TOTL, CC BY 4.0.
```

Three documents state their own percentage (Switzerland 107, Norway about 45, Poland 3.8). The program checks its division against each of them and exits with an error if they disagree.

## Read this before you compare the rows

The seven rows of the first block are not the same thing counted seven times.

- Switzerland counts places in blast and NBC shelters; its law requires one for every inhabitant. Its own report divides by a rounded 8.7 million people and gets 107; the World Bank's population gives 106.
- Finland counts places in Rescue Act shelters, workplace and public shelters included.
- Sweden's 7 million is a rounded figure in a government bill; none has been built since 2002.
- Denmark's figure is mostly rooms in ordinary buildings that the owner must make ready when the minister orders it (3,437,760 of 3,680,747).
- Norway's "almost 2.5 million" is rounded, and its building duty has been paused since 1998.
- Poland's figure covers shelters and hiding places. The same audit lists 49 million "places of temporary shelter", shown in its own block, and calls the data unreliable.
- Germany's figure is the capacity of the 578 public shelters still designated. Its government described them in January 2025 as neither functional nor ready for use.

South Korea's and the United States' rows are in their own blocks because they count existing rooms: floor area in designated basements, car parks and stations (South Korea), and fallout spaces identified by survey in existing buildings (United States, 1970 and 1977). The 2026 counts are divided by the 2025 population, the latest the World Bank has published; the table says so on each such row.

## Run it

Python 3.10 or later, standard library only.

```
python places_per_100.py            # the table with sources
python places_per_100.py --plain    # the table without the source column
python places_per_100.py --write    # also writes out/places_per_100.csv and .txt
python -m unittest discover -s tests
```

`fetch_population.py` refreshes the population snapshot from the World Bank API. The snapshot is committed, so the calculation runs offline and always against the same numbers; its SHA-256 is in `data/population_worldbank.meta.json` and a test checks it.

## Files

| File | What it is |
| --- | --- |
| `places_per_100.py` | The division, the cross-check and the table |
| `data/shelter_places.csv` | One row per official count: places, year, what is counted, document, page |
| `data/population_worldbank.csv` | World Bank SP.POP.TOTL, 1960 to 2025, for the countries used |
| `fetch_population.py` | Rebuilds the population snapshot |
| `tests/test_places.py` | 27 tests: the arithmetic, the cross-check, the committed data |
| `korea/korea_shelters.py` | Sums South Korea's open shelter file; see `korea/README.md` for the download |
| `out/` | Output of the run shown in the video |

## Sources of the counts

Each row of `data/shelter_places.csv` names its document and page. In short: BABS, Konzept Schutzbauten (2023), p. 9 (Switzerland); Ministry of the Interior of Finland, report VN 2023:57, annex 2 (Finland); Prop. 2025/26:142, p. 21 (Sweden); Folketinget, FOU Bilag 205 (Denmark); Norwegian Ministry of Justice, consultation paper of June 2026, p. 38 (Norway); NIK audit P/23/061, p. 77 (Poland); Bundestag paper 21/9008, p. 3 (Germany); GAO reports B-133209 (1971), p. 16, and LCD-76-464 (1977), p. 32 (United States); MOIS open dataset 15044951 (South Korea).

## Licence

The code is under the MIT licence (see `LICENSE`). The population snapshot is World Bank data, CC BY 4.0. The counts in `data/shelter_places.csv` are figures from the official documents named in each row; the documents themselves are not part of this repository and are not covered by the licence. South Korea's raw shelter file is not included; `korea/README.md` says where to download it and gives its SHA-256.
