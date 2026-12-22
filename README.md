# Anime ids

Tabella ridotta che collega gli id TMDB agli id AniList e MyAnimeList, con stagione e scarto degli episodi.
Serve a trovare un anime per id nei siti che usano AniList e MyAnimeList, partendo da una serie o da un film di TMDB.

Il file `anime_ids.json` viene rigenerato ogni giorno da una GitHub Action a partire da
[Fribb/anime-lists](https://github.com/Fribb/anime-lists) e, per i film che li mancano, da
[anibridge/anibridge-mappings](https://github.com/anibridge/anibridge-mappings) (licenza MIT).

Il file `aggiunte.json` completa le fonti con controlli fatti su TMDB per titolo e data di uscita:
`voci` sono gli abbinamenti che mancano, `spariti` gli id che TMDB ha cancellato, `scarti` la numerazione degli speciali.

## Formato

```
{"v": 1,
 "tv":   {"<id serie TMDB>": [[stagione TMDB, id AniList, id MAL, scarto episodi, tipo], ...]},
 "film": {"<id film TMDB>":  [[id AniList, id MAL], ...]}}
```

Scarto episodi: numero da togliere all'episodio TMDB per avere l'episodio della scheda.
Esempio: stagione 3 con scarto 12, il 3x13 di TMDB e l'episodio 1 di quella scheda.
Negli speciali (stagione 0) lo scarto puo essere `null`: su TMDB non c'e una puntata sicura e conviene tenere il titolo del sito.

## Uso manuale

```
python3 genera.py
```
