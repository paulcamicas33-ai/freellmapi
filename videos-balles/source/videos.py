"""Les 10 vidéos, dans l'ordre du classement (1 = celle que je crois la plus forte)."""

FUR_ELISE = [76, 75, 76, 75, 76, 71, 74, 72, 69, 60, 64, 69, 71, 64, 68, 71, 72, 64,
             76, 75, 76, 75, 76, 71, 74, 72, 69, 60, 64, 69, 71, 64, 72, 71, 69]
ODE = [64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 64, 62, 62,
       64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60,
       62, 62, 64, 60, 62, 64, 65, 64, 60, 62, 64, 65, 64, 62, 60, 62, 55,
       64, 64, 65, 67, 67, 65, 64, 62, 60, 60, 62, 64, 62, 60, 60]
ODE = [m + 12 for m in ODE]
NACHTMUSIK = [67, 62, 67, 62, 67, 62, 67, 71, 74, 72, 69, 72, 69, 72, 69, 66, 69, 62,
              67, 67, 71, 69, 67, 67, 66, 66, 69, 72, 66, 69, 67, 67, 71, 69, 67, 67, 66, 66, 69, 72, 66, 67]
BIRTHDAY = [67, 67, 69, 67, 72, 71, 67, 67, 69, 67, 74, 72, 67, 67, 79, 76, 72, 71, 69, 77, 77, 76, 72, 74, 72]
MOUNTAIN_KING = [59, 61, 62, 64, 66, 62, 66, 65, 61, 65, 64, 60, 64,
                 59, 61, 62, 64, 66, 62, 66, 71, 69, 66, 62, 66, 69]
MOUNTAIN_KING = [m + 12 for m in MOUNTAIN_KING]
TWINKLE = [60, 60, 67, 67, 69, 69, 67, 65, 65, 64, 64, 62, 62, 60,
           67, 67, 65, 65, 64, 64, 62, 67, 67, 65, 65, 64, 64, 62,
           60, 60, 67, 67, 69, 69, 67, 65, 65, 64, 64, 62, 62, 60]
TWINKLE = [m + 12 for m in TWINKLE]
CANON = [78, 76, 74, 73, 71, 69, 71, 73, 74, 73, 71, 69, 67, 66, 67, 64,
         62, 66, 69, 67, 66, 62, 66, 64, 62, 59, 62, 69, 67, 71, 69, 67, 66, 62, 64, 73, 74, 78, 81, 69, 71, 67, 69, 66, 62, 74]
AU_CLAIR = [72, 72, 72, 74, 76, 74, 72, 76, 74, 74, 72, 72, 72, 72, 74, 76, 74, 72, 76, 74, 74, 72,
            74, 74, 74, 74, 69, 69, 74, 72, 71, 69, 67, 72, 72, 72, 74, 76, 74, 72, 76, 74, 74, 72]
MINUET = [74, 67, 69, 71, 72, 74, 67, 67, 76, 72, 74, 76, 78, 79, 67, 67,
          72, 74, 72, 71, 69, 71, 72, 71, 69, 67, 66, 67, 69, 71, 67, 71, 69]

BASE = dict(rings=10, r_min=150, r_max=470, gap_deg=40, spin=0.9, ball_r=26, thick=10,
            gravity=1400, rest=1.0, speed_grow=1.0, v0=700, hud="rings")

VIDEOS = [
    dict(BASE, slug="01_quelle-chanson-joue-la-balle", melody=FUR_ELISE, root=57, bass=True,
         title=["Quelle chanson", "joue la balle ?"], reveal=["Für Elise", "Beethoven (1810)", "Tu l'avais trouvée ?"],
         rings=8, gap_deg=36, spin=1.0, bg_top=(20, 8, 40), bg_bot=(2, 2, 10), hue0=0.75, target=(28, 36)),
    dict(BASE, slug="02_nomme-la-chanson-avant-qu-elle-sorte", melody=ODE, root=60, timer="auto",
         title=["Nomme la chanson", "avant que la balle sorte !"], reveal=["L'Hymne à la joie", "Beethoven (1824)", "Tu l'as eue à combien ?"],
         rings=10, gap_deg=48, bg_top=(5, 25, 45), bg_bot=(0, 2, 8), hue0=0.5, target=(24, 30)),
    dict(BASE, slug="03_combien-de-rebonds-pour-la-forme-finale", melody=[60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84],
         rings=1, r_min=440, r_max=440, gap_deg=55, spin=0.8, ball_r=24, root=60,
         evolve=True, evolve_levels=7, evolve_every=9, evolve_grow=9,
         evolve_shapes=["circle", 3, 4, 5, 6, 8, "star"],
         evolve_names=["Bille", "Triangle", "Carré", "Pentagone", "Hexagone", "Octogone", "ÉTOILE"],
         hud="level", title=["Combien de rebonds", "pour la forme finale ?"], reveal=["FORME FINALE !", "Tu avais deviné combien ?"],
         bg_top=(35, 10, 10), bg_bot=(5, 0, 0), hue0=0.02, speed_grow=1.01, target=(30, 40)),
    dict(BASE, slug="04_5-millions-d-anneaux", melody=NACHTMUSIK, root=67, rings=1, r_min=360, r_max=360,
         exp_total=5_000_000, exp_band=28, hud="exp", thick=4, ball_r=20, v0=350, vmin=280, gravity=700,
         title=["La balle peut-elle s'échapper", "de 5 000 000 d'anneaux ?"], reveal=["LIBRE !", "Mozart a tout cassé"],
         bg_top=(10, 10, 30), bg_bot=(0, 0, 0), hue0=0.55, target=(25, 30)),
    dict(BASE, slug="05_devine-la-musique", melody=BIRTHDAY, root=60,
         title=["Devine la musique", "en moins de 10 rebonds"], reveal=["Joyeux anniversaire !", "Tu l'avais en combien ?"],
         rings=9, gap_deg=38, spin=0.8, bg_top=(40, 10, 35), bg_bot=(5, 0, 8), hue0=0.85, target=(24, 32)),
    dict(BASE, slug="06_attends-la-fin", melody=MOUNTAIN_KING, bruh=True, speed_grow=1.012, vmax=3000,
         title=["Attends la fin...", "(monte le son)"], reveal=["Grieg n'a pas écrit ça"],
         rings=12, gap_deg=34, spin=1.1, bg_top=(10, 30, 15), bg_bot=(0, 4, 0), hue0=0.3, target=(28, 38)),
    dict(BASE, slug="07_42-notes-42-anneaux", melody=TWINKLE, note_on="break", hud="notes", root=72,
         rings=42, r_min=90, r_max=480, thick=5, gap_deg=0, spin=0.0, ball_r=14, v0=700, break_on_hit=True,
         title=["42 notes. 42 anneaux.", "Chaque rebond casse un anneau"], reveal=["Ah ! vous dirai-je, maman", "Ça t'est resté dans la tête ?"],
         bg_top=(5, 5, 30), bg_bot=(0, 0, 5), hue0=0.6, target=(28, 42)),
    dict(BASE, slug="08_canon-de-pachelbel-mais-la-balle-doit-s-echapper", melody=CANON, root=62, bass=True,
         title=["Canon de Pachelbel,", "mais la balle doit s'échapper"], reveal=["Libre.", "Quelle musique ensuite ?"],
         rings=4, r_min=230, r_max=460, gap_deg=30, spin=0.6, thick=14, ball_r=26, bright=0.6,
         bg_top=(30, 20, 5), bg_bot=(4, 2, 0), hue0=0.1, target=(28, 40)),
    dict(BASE, slug="09_essaie-de-ne-pas-chanter", melody=AU_CLAIR, root=60,
         title=["Essaie de ne pas chanter", "jusqu'à la sortie"], reveal=["Au clair de la lune", "Tu as chanté. Avoue."],
         rings=10, gap_deg=40, spin=0.9, bg_top=(5, 20, 40), bg_bot=(0, 0, 6), hue0=0.58, target=(26, 36)),
    dict(BASE, slug="10_le-polygone-peut-il-s-echapper", melody=MINUET, root=67, shape=6, ball_r=30,
         title=["Le polygone peut-il", "s'échapper ?"], reveal=["OUI !", "Le prochain : un triangle ?"],
         rings=7, r_min=180, gap_deg=48, spin=0.9, bg_top=(15, 15, 15), bg_bot=(0, 0, 0), hue0=0.12, target=(26, 38)),
]


SFX = {
    "01": dict(title=["Tu connais", "cette chanson ?"], reveal=["Dis le titre", "en commentaire !"]),
    "02": dict(reveal=["Tu l'avais ?", "Écris ton temps en commentaire"]),
    "03": dict(),
    "04": dict(reveal=["LIBRE !", "Tout est cassé"]),
    "05": dict(reveal=["Alors, c'était quoi ?", "Réponse en commentaire"]),
    "06": dict(reveal=["Personne n'avait prévu ça"]),
    "07": dict(title=["42 rebonds. 42 anneaux.", "Chaque rebond casse un anneau"], hud="rings",
               reveal=["42/42 !", "Satisfaisant ou pas ?"]),
    "08": dict(title=["Ce son,", "mais la balle doit s'échapper"], reveal=["Libre.", "Quel son ensuite ?"]),
    "09": dict(reveal=["Tu as chanté.", "Avoue."]),
    "10": dict(),
}
VIDEOS_SFX = [dict(v, sfx_only=True, slug=v["slug"] + "_sans-musique", **SFX[v["slug"][:2]]) for v in VIDEOS]


M = "musiques/"
CREDIT = "Musique : {} - Kevin MacLeod - CC BY 4.0"
MEME = {
    "01": dict(music="monkeys", name="Monkeys Spinning Monkeys", title=["Tu connais", "cette musique ?"],
               reveal=["Monkeys Spinning Monkeys", "Kevin MacLeod", "Tu l'avais reconnue ?"]),
    "02": dict(music="snitch", name="Sneaky Snitch", title=["Nomme la musique", "avant que la balle sorte !"],
               reveal=["Sneaky Snitch", "Kevin MacLeod", "Tu l'as eue à combien ?"]),
    "03": dict(music="itty", name="Itty Bitty 8 Bit"),
    "04": dict(music="pixel", name="Pixel Peeker Polka", reveal=["LIBRE !", "Tout est cassé"]),
    "05": dict(music="duck", name="Fluffing a Duck", reveal=["Fluffing a Duck", "Kevin MacLeod", "Tu l'avais en combien ?"]),
    "06": dict(music="forecast", name="Local Forecast", reveal=["Personne n'avait prévu ça"]),
    "07": dict(music="carefree", name="Carefree", title=["42 rebonds. 42 anneaux.", "Chaque rebond casse un anneau"],
               hud="rings", reveal=["42/42 !", "Satisfaisant ou pas ?"]),
    "08": dict(music="investigations", name="Investigations", title=["Cette musique,", "mais la balle doit s'échapper"],
               reveal=["Libre.", "Quelle musique ensuite ?"]),
    "09": dict(music="cipher", name="Cipher", title=["Essaie de ne pas bouger", "la tête jusqu'à la sortie"],
               reveal=["Tu as bougé.", "Avoue."]),
    "10": dict(music="merry", name="Merry Go"),
}
NAMES = {"01": "tu-connais-cette-musique", "02": "nomme-la-musique-avant-la-sortie", "03": "forme-finale",
         "04": "5-millions-d-anneaux", "05": "devine-la-musique", "06": "attends-la-fin-bruh",
         "07": "42-rebonds-42-anneaux", "08": "cette-musique-mais-la-balle-doit-s-echapper",
         "09": "essaie-de-ne-pas-bouger-la-tete", "10": "le-polygone-peut-il-s-echapper"}
VIDEOS_MEME = []
for v in VIDEOS:
    o = dict(MEME[v["slug"][:2]])
    key, name = o.pop("music"), o.pop("name")
    VIDEOS_MEME.append(dict(v, sfx_only=True, sfx_peak=0.35, music=M + key + ".mp3", music_gain=0.8,
                            credit=CREDIT.format(name), slug=v["slug"][:2] + "_" + NAMES[v["slug"][:2]], **o))

# Version "rebonds espacés" : balle plus lente, cercles plus grands, moins d'anneaux,
# pour laisser à chaque extrait de musique le temps de jouer puis une vraie pause.
CALME = dict(min_gap=0.33, gravity=800, v0=520, vmin=430, vmax=950, speed_grow=1.0, ball_r=24, seg_max=0.55)
SLOW = {
    "01": dict(CALME, rings=5, r_min=250, r_max=470, gap_deg=34, target=(26, 38)),
    "02": dict(CALME, rings=5, r_min=250, r_max=470, gap_deg=40, target=(24, 34)),
    "03": dict(min_gap=0.33, gap_deg=60, evolve_every=6, gravity=900, v0=520, vmin=430, vmax=1000, speed_grow=1.0, seg_max=0.55, target=(28, 40)),
    "04": dict(seg_max=0.6, min_gap=0.33),
    "05": dict(CALME, rings=5, r_min=250, r_max=470, gap_deg=36, target=(24, 36)),
    "06": dict(CALME, rings=6, r_min=240, r_max=470, gap_deg=32, speed_grow=1.006, vmax=1250, target=(28, 40)),
    "07": dict(min_gap=0.33, rings=42, r_min=150, r_max=480, gravity=800, v0=480, vmin=420, vmax=900, ball_r=14, seg_max=0.55, target=(26, 42)),
    "08": dict(CALME, rings=4, r_min=260, r_max=470, gap_deg=30, target=(26, 40)),
    "09": dict(CALME, rings=5, r_min=255, r_max=470, gap_deg=37, target=(26, 38)),
    "10": dict(CALME, rings=5, r_min=250, r_max=470, gap_deg=42, ball_r=28, target=(26, 38)),
}
VIDEOS_MEME = [dict(v, **SLOW[v["slug"][:2]]) for v in VIDEOS_MEME]
