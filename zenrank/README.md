# ZenRank – Shorts « la balle s'échappe » 100 % code

Tout est généré par code : physique 2D maison (numpy), rendu cairo antialiasé, sons synthétisés (numpy/scipy), mastering −16 LUFS, ffmpeg. Aucun crédit, aucun modèle vidéo, aucun clip d'autrui. Chaque vidéo est déterministe : même graine = même vidéo.

## Lancer

```bash
pip install pycairo numpy scipy pyloudnorm   # + ffmpeg, police Poppins installée (Google Fonts, OFL)
cd zenrank/escape
python3 v1.py preview      # 12 images PNG dans out/prev1 avant de rendre
python3 v1.py render       # out/01_escape_1500_rings.mp4 (~1 min 20 de rendu sur 4 cœurs)
```

`v1_config.py`, `v3_config.py`, `v4_config.py`, `v5_config.py` contiennent la recherche de graine (`python3 v1_config.py 0 400`) : on simule des centaines de graines et on garde celle qui donne le bon scénario (accroche dans la 1re seconde, dernier anneau atteint vers 17–20 s, environ 5 s de galère, évasion avant 27 s).

Fichiers : `engine.py` (physique), `render.py` (cairo + pipe ffmpeg), `audio.py` (marimba, kalimba, verre, bois, cordes pincées, craquements, souffle, coups graves, réverbération, limiteur, LUFS), `fx.py` (éclats, confettis).

## Les 5 variantes (15/12/2026)

| # | Fichier | Titre | Mécanique | Durée | Graine | Points clés |
|---|---------|-------|-----------|-------|--------|-------------|
| 1 | 01_escape_1500_rings.mp4 | Can the Ball Escape All 1500 Rings? | anneaux qui se resserrent ; le tunnel se referme d'un coup puis se reforme dans une autre direction (8 fois) | 25,7 s | 341 | 172 anneaux dès la 1re s, dernier anneau doré à 18,6 s, évasion à 23,3 s |
| 2 | 02_when_is_it_full.mp4 | When Is It FULL? | la balle gagne 0,74 % d'aire à chaque rebond | 26,7 s | DR=0,74 | 154 rebonds, rythme qui accélère, pleine à 24,1 s |
| 3 | 03_x4_vs_x5.mp4 | ×4 vs ×5 – Which Breaks All Lines First? | 2 arènes, 4 balles contre 5, 50 lignes chacune | 28,2 s | 95 | 6 changements de leader, ×4 gagne à 25,65 s, ×5 bloqué à 49/50 |
| 4 | 04_escape_shapes_pastel.mp4 | Can the Ball Escape All 200 Shapes? | carrés → triangles → étoiles imbriqués, tunnel infini, pastel clair | 25,6 s | 29 | dernière forme à 17,9 s, évasion à 23,2 s |
| 5 | 05_ranking_most_rings.mp4 | Which Ball Breaks the Most Rings? | 5 balles/5 sons, anneau crédité à la balle qui le casse, élimination toutes les 4,5 s | 27,4 s | 118 | classement rempli de #5 à #1 : BLUE 6, YELLOW 14, RED 25, PURPLE 37, GREEN 68 |

Toutes : 1080x1920, 30 i/s, H.264 + AAC 48 kHz, −16,0 LUFS intégrés, pic vrai ≤ −1,5 dBTP.

## Résultats (à remplir après publication)

Médiane des 20 derniers Shorts de la chaîne = ____ vues. Un hit = au moins 3 × la médiane.

| # | Publiée le | Heure | Vues 24 h | Vues 7 j | Rétention moy. | Ratio vs médiane | Verdict |
|---|------------|-------|-----------|----------|----------------|------------------|---------|
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |
| 4 | | | | | | | |
| 5 | | | | | | | |

## Ce qu'on a appris (techniques, pour ne pas refaire les mêmes essais)

- **Espacement des anneaux ≥ diamètre de la balle + épaisseur + marge.** Avec 11 px d'écart pour une balle de 25 px, la balle se coince dans l'ouverture : l'anneau suivant la repousse avant que son centre ait franchi l'anneau. 30 px pour une balle de 22 px fonctionne.
- **« 1500 anneaux en 25 s » n'est possible qu'avec des cascades** : des groupes de 140 à 300 anneaux dont les ouvertures sont alignées (tunnel), séparés par des ruptures où la balle galère. Sans ça on plafonne à ~50 anneaux/s.
- **La caméra doit dézoomer quand la balle file plus vite que le resserrement**, sinon elle sort de l'image (zoom automatique lissé, avec anticipation de 6 images).
- **Formes imbriquées (carré/triangle/étoile)** : un resserrement par soustraction de pixels crée des vides énormes entre familles de formes. Il faut resserrer par facteur d'échelle (tailles géométriques), ce qui donne un effet de tunnel infini. Toutes les formes d'une même bande tournent ensemble (sinon elles se croisent) ; c'est la position de l'ouverture qui varie.
- **Anneaux fixes (non cassables) = trop lent** : la balle reste coincée dans le couloir entre deux anneaux. Pour le classement à 5 balles, mieux vaut des anneaux partagés qui cassent et un score par balle.
- **Son** : en cascade, plafonner les notes de rebond (1 note max toutes les 110 ms) et baisser les craquements ; sinon le bruit large bande écrase les notes de marimba au mastering.
- Rendu : ~45 ms par image en 1080x1920, donc ~1 min 15 par vidéo ; la recherche de graines prend 1 à 8 min sur 4 cœurs.

- **Traversée droite (retour du 15/12)** : avec gravité et tunnels légèrement en spirale, la balle passait en diagonale et frottait les bords des ouvertures, ce qui est ennuyeux à regarder. Corrigé dans la v1 : plus de gravité, vitesse constante (1400 px/s), ouvertures parfaitement alignées dans chaque bande, la balle repart dans l'axe du centre à chaque anneau cassé (`straighten`), rotation des tunnels lente (0,6 à 1,4 rad/s), petite déviation aléatoire de ±0,22 rad sur les rebonds pour qu'elle « cherche » l'ouverture suivante.

- **Tunnel qui se referme et se reforme ailleurs (retour du 15/12, 2e)** : décaler simplement la phase du tunnel ne marche pas, la balle tape juste le bord. Ce qui marche, c'est un tunnel piloté par la balle (`Tunnel` dans `v1_config.py`).
  - Après 100 à 210 anneaux, le tunnel claque : les anneaux pivotent en 0,22 s, en vague depuis l'anneau de la balle vers l'extérieur, et s'alignent dans une nouvelle direction. Ils flashent en blanc pendant le pivot et on entend un « zip » de clics bois.
  - Deux cas. Dans 40 % des cas, le nouveau tunnel est pile derrière la balle : elle tape, rebondit et repart en ligne droite de l'autre côté. Sinon, il est décalé de 0,75 à 1,45 rad et tourne lentement (0,55 à 0,75 rad/s) vers l'axe de la balle, puis se bloque dès qu'il lui fait face.
  - Rebonds radiaux (`radial_bounce`) avec ±0,09 rad de déviation, pour que la balle file toujours en ligne droite en passant par le centre.
  - Les pièges rencontrés :
    - Un tunnel qui tourne plus vite que ~0,85 rad/s « passe » entre deux rebonds sans que la balle le trouve : il doit rester face à un point au moins le temps d'un aller-retour de la balle (~0,7 s).
    - Avec des rebonds réfléchis (et non radiaux), la balle dessine une étoile qui dérive, et la recherche peut durer 10 s.
    - Un anneau qui pivote ne doit pas transmettre sa vitesse à la balle (`om` à 0), sinon elle est projetée de travers.
    - Le rebond radial ne s'applique qu'aux parois vues de l'intérieur, sinon la balle reste coincée dans l'ouverture.
  - Résultat : recherches de 0,6 à 2,5 s, 7 à 8 fermetures par vidéo.

## Variante 5 vs les 4 autres

Pronostic avant publication (à vérifier avec le tableau) : la 5 devrait faire moins de vues que les 1 et 3. Elle demande de lire plus (classement, minuteur, scores), et le format « ranking » plafonne à ~1,3 k vues sur la chaîne. Elle a deux atouts : plusieurs mini-climax (une élimination toutes les 4,5 s) et un vrai « parie sur ta couleur », bon pour les commentaires. Si elle dépasse la médiane de la 1, on garde le format.

- **Recherche plus longue, son plus clair (retour du 15/12, 3e)** : la balle repartait après 1 ou 2 rebonds (cas « tunnel juste derrière »). Supprimé : le nouveau tunnel s'ouvre toujours à 50–90° de la trajectoire et esquive la ligne de la balle tant qu'elle n'a pas fait 3 à 5 rebonds, puis pivote vers elle et se verrouille (4 à 7 rebonds, ~1 à 1,5 s de recherche). Vitesse 1900 px/s pour que la destruction aille plus vite. Son : rebonds une octave plus haut (262–1320 Hz) avec une touche de verre, casses en « ting » verre/kalimba 523–1760 Hz, craquement grave réduit. Graine 94.

- **Vrai mur + musique qui repart (retour du 15/12, 4e, vidéo de référence « Ringbreak »)** : au lieu de faire pivoter les anneaux, le tunnel est maintenant *scellé* par un vrai mur plein (les anneaux passent à une forme sans ouverture, en vague depuis l'anneau de la balle, flash blanc). La balle rebondit 2 à 4 fois sur le mur, puis le mur se rouvre (vague) avec l'ouverture dans une autre direction, qui pivote vers la balle comme avant. Son : la mélodie repart dans les graves à chaque nouveau tunnel, avec un « drop » (kick + accord) quand la balle passe le mur, et un coup sourd à la fermeture. Pas de musique de la vidéo de référence (protégée) : tout est synthétisé.

- **Direction des tunnels variable (retour du 15/12, 5e)** : le rebond radial gardait toujours le même axe (vertical). Maintenant, à chaque fermeture, le mur qui se referme fait glisser la balle autour du centre de 0,9 à 2,2 rad (`Tunnel.slide`, sur 0,45 s), donc le tunnel suivant part dans une direction quelconque. Piège : une rotation de la vitesse seule ne marche pas (le mur qui se contracte repousse la balle vers le centre et efface le cap). Graine 12.
