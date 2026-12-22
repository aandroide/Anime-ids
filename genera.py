# -*- coding: utf-8 -*-
# Genera anime_ids.json: tabella ridotta da id TMDB a id AniList e MyAnimeList.
# Fonti: https://github.com/Fribb/anime-lists (anime-list-full.json) e, per i film che li mancano,
#        https://github.com/anibridge/anibridge-mappings (mappings.min.json, licenza MIT).
#
# Formato del file generato:
#   {"v": 1,
#    "tv":   {"<id serie TMDB>": [[stagione TMDB, id AniList, id MAL, scarto episodi, tipo], ...]},
#    "film": {"<id film TMDB>":  [[id AniList, id MAL], ...]}}
# scarto episodi: numero da togliere all'episodio TMDB per avere l'episodio della scheda
#   (esempio: stagione 3, scarto 12: il 3x13 di TMDB e l'episodio 1 di quella scheda).
# Valori mancanti: null.
#
# Uso: python3 genera.py [file Fribb locale] [file AniBridge locale]   (senza argomenti scarica le fonti)

import json
import sys
import urllib.request

FONTE = 'https://raw.githubusercontent.com/Fribb/anime-lists/master/anime-list-full.json'
FONTE_FILM = 'https://github.com/anibridge/anibridge-mappings/releases/download/v3/mappings.min.json'
USCITA = 'anime_ids.json'
AGGIUNTE = 'aggiunte.json'   # id trovati su TMDB per titolo e data di uscita, e id che TMDB ha cancellato
MINIMO_SERIE = 3000   # sotto questa soglia la fonte e considerata rotta e il file non viene toccato
MINIMO_FILM = 2000    # lo stesso per i film: senza AniBridge sono circa 1350
TIPI_FILM = ('MOVIE', 'SPECIAL', 'OVA', 'ONA')
# film che le fonti non hanno o abbinano male, controllati a mano: id MyAnimeList -> id film TMDB
CORREZIONI = {
    1094: 1051942,    # One Piece - Avventura nell'ombelico dell'oceano
    1237: 693356,     # One Piece - Un tesoro grande un sogno
    1238: 364728,     # One Piece - L'ultima esibizione
    2020: 364982,     # One Piece - Le avventure del detective Cappello di Paglia
    2969: 13981,      # Appleseed Ex Machina
    7536: 187795,     # Armored Troopers VOTOMS: Pailsen Files - Il Film
    13709: 1644970,   # Afro Samurai, il film
}


def _leggi(percorso=None, fonte=FONTE):
    if percorso:
        with open(percorso, encoding='utf-8') as f:
            return json.load(f)
    with urllib.request.urlopen(fonte, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))


def _numero(valore, chiave='tmdb'):
    if isinstance(valore, dict):
        valore = valore.get(chiave)
    return valore if isinstance(valore, int) else None


def _film(collegamenti, anilist, mal):
    # id del film TMDB: dalle correzioni, oppure da AniBridge se ne indica uno e uno solo
    if mal in CORREZIONI:
        return CORREZIONI[mal]
    trovati = set()
    for chiave in ('mal:%s' % mal, 'anilist:%s' % anilist):
        for destinazione in collegamenti.get(chiave) or {}:
            if destinazione.startswith('tmdb_movie:'):
                trovati.add(int(destinazione.split(':')[1]))
    return trovati.pop() if len(trovati) == 1 else None


def _aggiungi(tv, film, aggiunte):
    # le fonti comandano: si aggiunge solo cio che non hanno. Prima si tolgono gli id che su TMDB non esistono piu
    spariti = aggiunte.get('spariti') or {}
    for elenco, chiave in ((tv, 'tv'), (film, 'film')):
        for numero in spariti.get(chiave) or []:
            elenco.pop(str(numero), None)
    anilist = set(v[1] for e in tv.values() for v in e) | set(v[0] for e in film.values() for v in e)
    mal = set(v[2] for e in tv.values() for v in e) | set(v[1] for e in film.values() for v in e)
    for x in aggiunte.get('voci') or []:
        a, m = x.get('anilist') or None, x.get('mal') or None
        if (a and a in anilist) or (m and m in mal):
            continue
        if x.get('film'):
            film.setdefault(str(x['film']), []).append([a, m])
        else:
            tv.setdefault(str(x['tv']), []).append([x.get('stagione'), a, m, x.get('scarto') or 0, x.get('tipo') or ''])


def genera(voci, collegamenti, aggiunte=None):
    tv, film = {}, {}
    for x in voci:
        anilist, mal = x.get('anilist_id'), x.get('mal_id')
        if not anilist and not mal:
            continue
        tmdb = x.get('themoviedb_id')
        if not isinstance(tmdb, dict):
            tmdb = {}
        serie = tmdb.get('tv')
        if isinstance(serie, int):
            tv.setdefault(str(serie), []).append(
                [_numero(x.get('season')), anilist or None, mal or None, _numero(x.get('episode_offset')) or 0,
                 x.get('type') or ''])
        titoli = tmdb.get('movie')
        if isinstance(titoli, int):
            titoli = [titoli]
        if not titoli and x.get('type') in TIPI_FILM:
            titoli = [_film(collegamenti, anilist, mal)]
        for t in titoli or []:
            if isinstance(t, int):
                film.setdefault(str(t), []).append([anilist or None, mal or None])
    _aggiungi(tv, film, aggiunte or {})
    # speciali (stagione 0): lo scarto delle fonti segue un altro sito, vale quello controllato con la data di uscita.
    # null: su TMDB non c'e una puntata sicura, restano i titoli del sito
    scarti = (aggiunte or {}).get('scarti') or {}
    for elenco in tv.values():
        for r in elenco:
            chiave = 'a%s' % r[1] if r[1] else 'm%s' % r[2]
            if r[0] == 0 and chiave in scarti:
                r[3] = scarti[chiave]
    for elenco in tv.values():
        elenco.sort(key=lambda r: (r[0] if r[0] is not None else 999, r[3] or 0, r[1] or 0))
    for elenco in film.values():
        elenco.sort(key=lambda r: (r[0] or 0, r[1] or 0))
    return {'v': 1,
            'tv': dict(sorted(tv.items(), key=lambda c: int(c[0]))),
            'film': dict(sorted(film.items(), key=lambda c: int(c[0])))}


def main():
    voci = _leggi(sys.argv[1] if len(sys.argv) > 1 else None)
    tabella = genera(voci, _leggi(sys.argv[2] if len(sys.argv) > 2 else None, FONTE_FILM), _leggi(AGGIUNTE))
    if len(tabella['tv']) < MINIMO_SERIE or len(tabella['film']) < MINIMO_FILM:
        print('Fonte incompleta: %d serie e %d film, file non aggiornato' % (len(tabella['tv']), len(tabella['film'])))
        return 1
    with open(USCITA, 'w', encoding='utf-8') as f:
        json.dump(tabella, f, separators=(',', ':'))
        f.write('\n')
    print('Serie: %d, film: %d' % (len(tabella['tv']), len(tabella['film'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
