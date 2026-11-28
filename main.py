# -*- coding: utf-8 -*-
"""
ACCORDS DE GUITARE ALEATOIRES - FX
Version 5.0 - APK Android (python-for-android) / PC

Interface graphique retravaillee :
  - fond degrade, cartes arrondies, boutons avec ombre et relief
  - icones dessinees (lecture, pause, precedent, suivant) : aucune
    dependance a la police
  - cases a cocher dessinees pour le choix des accords
  - nom de l'accord en gros (C) + nom francais en dessous (DO)
  - pastilles "1er son / 2e son", barre de progression avec repere,
    temps restant, barre d'avancement de la sequence
  - apparition en fondu de l'image a chaque accord
  - voile "PAUSE" sur l'image

Fonctions : tirage equilibre, precedent / suivant, repetition
acceleree sur +/-, mode revision, reglages sauvegardes
(reglages.json), pause automatique en arriere-plan, bouton Retour
Android, clavier (espace, fleches, echap), diagnostic.txt et erreur.txt.
"""

import json
import math
import os
import random
import sys
import traceback
from functools import lru_cache

import pygame

# ============================================================
# 1 - CONFIGURATION
# ============================================================

NOM_APPLI = "Accords de guitare FX"
DOSSIER_ANDROID = "/storage/emulated/0/Python"
FPS = 30
DELAI_BIBLIO_MS = 4000   # bibliotheque : pause entre les deux sons
DUREE_FONDU_MS = 250

# (nom de fichier, groupe, texte francais affiche a cote du nom)
# Les fichiers sont deduits automatiquement du nom :
#   ImagesAccords/<nom>_D.PNG
#   SonsAccords/<nom>_A.ogg  (corde par corde)
#   SonsAccords/<nom>_G.ogg  (toutes les cordes)
GROUPES = ["Majeurs", "Mineurs", "Septièmes", "Spéciaux"]

ACCORDS_DEF = [
    # --- Majeurs ---
    ("C - DO", 0, "DO majeur"),
    ("D - RE", 0, "RE majeur"),
    ("E - MI", 0, "MI majeur"),
    ("F - FA", 0, "FA majeur"),
    ("G - SOL", 0, "SOL majeur"),
    ("A - LA", 0, "LA majeur"),
    ("B - SI", 0, "SI majeur"),
    ("Bb - SIb", 0, "SI bémol majeur"),
    # --- Mineurs ---
    ("Dm - REm", 1, "RE mineur"),
    ("Em - MIm", 1, "MI mineur"),
    ("Am - LAm", 1, "LA mineur"),
    ("Bm - SIm", 1, "SI mineur"),
    ("Cm - DOm", 1, "DO mineur"),
    ("Fm - FAm", 1, "FA mineur"),
    ("Gm - SOLm", 1, "SOL mineur"),
    ("F#m - FA#m", 1, "FA dièse mineur"),
    # --- Septièmes (dominante) ---
    ("D7 - RE7", 2, "RE septième"),
    ("A7 - LA7", 2, "LA septième"),
    ("E7 - MI7", 2, "MI septième"),
    ("G7 - SOL7", 2, "SOL septième"),
    ("C7 - DO7", 2, "DO septième"),
    ("B7 - SI7", 2, "SI septième"),
    ("F7 - FA7", 2, "FA septième"),
    # --- Spéciaux ---
    ("Cmaj7 - DOmaj7", 3, "DO septième majeure"),
    ("Dmaj7 - REmaj7", 3, "RE septième majeure"),
    ("Fmaj7 - FAmaj7", 3, "FA septième majeure"),
    ("Am7 - LAm7", 3, "LA mineur septième"),
    ("Em7 - MIm7", 3, "MI mineur septième"),
    ("Dm7 - REm7", 3, "RE mineur septième"),
    ("Dsus2 - REsus2", 3, "RE suspendu 2"),
    ("Dsus4 - REsus4", 3, "RE suspendu 4"),
    ("Asus2 - LAsus2", 3, "LA suspendu 2"),
    ("Asus4 - LAsus4", 3, "LA suspendu 4"),
    ("Esus4 - MIsus4", 3, "MI suspendu 4"),
    ("Cadd9 - DOadd9", 3, "DO ajout 9"),
]

ACCORDS = [a[0] for a in ACCORDS_DEF]
GROUPE_DE = [a[1] for a in ACCORDS_DEF]
TEXTE_FR = [a[2] for a in ACCORDS_DEF]

# Accords a barre : uniquement dans la bibliotheque (fichiers "<nom> (barre)")
NOMS_BARRES = ["F - FA", "Fm - FAm", "Bb - SIb", "B - SI", "Bm - SIm",
               "Cm - DOm", "Gm - SOLm", "F#m - FA#m", "F7 - FA7"]
BARRES_DEF = [
    (f"{nom} (barre)", TEXTE_FR[ACCORDS.index(nom)] + " (barré)")
    for nom in NOMS_BARRES
]


def construire_biblio():
    """Liste de la bibliotheque : titres de section + accords."""
    items = []
    for g, nom_groupe in enumerate(GROUPES):
        items.append(("titre", nom_groupe))
        for i, (nom, groupe, fr) in enumerate(ACCORDS_DEF):
            if groupe == g:
                items.append(("accord", nom, nom.split(" - ")[0], fr))
    items.append(("titre", "Accords barrés"))
    for nom, fr in BARRES_DEF:
        items.append(("accord", nom, nom.split(" - ")[0], fr))
    return items


BIBLIO = construire_biblio()
PREMIER_ACCORD = next(k for k, it in enumerate(BIBLIO) if it[0] == "accord")

# Bornes des reglages numeriques : (minimum, maximum)
LIMITES = {
    "temps_entre_sons": (0, 30),
    "intervalle": (0, 60),
    "nombre_sequences": (1, 500),
}

# ---- Palette ----
FOND_HAUT = (16, 20, 32)
FOND_BAS = (30, 38, 60)
CARTE = (34, 42, 64)
CARTE_BORD = (56, 68, 98)
CHAMP = (22, 28, 44)

TEXTE = (236, 241, 250)
TEXTE_DOUX = (150, 162, 190)
NOIR = (0, 0, 0)
BLANC = (255, 255, 255)

ACCENT = (70, 140, 250)
VERT = (95, 230, 140)
JAUNE = (255, 206, 84)
ROUGE = (240, 86, 98)
GRIS = (72, 82, 108)
BLEU_PUCE = (44, 92, 170)


EST_ANDROID = "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ


def dossier_donnees():
    """Dossier prive de l'appli (reglages) : toujours inscriptible."""
    prive = os.environ.get("ANDROID_PRIVATE")
    if prive and os.path.isdir(prive):
        return prive
    return None


def trouver_dossier():
    """Dossier du script s'il contient les ressources, sinon Android."""
    candidats = []
    try:
        candidats.append(os.path.dirname(os.path.abspath(__file__)))
    except NameError:
        pass
    candidats.append(DOSSIER_ANDROID)
    for dossier in candidats:
        if os.path.isdir(os.path.join(dossier, "ImagesAccords")):
            return dossier
    return DOSSIER_ANDROID


DOSSIER = trouver_dossier()
DOSSIER_DONNEES = dossier_donnees() or DOSSIER


def clamp(valeur, mini, maxi):
    return max(mini, min(maxi, valeur))


def melanger(couleur, cible, t):
    """Couleur intermediaire entre couleur et cible (t entre 0 et 1)."""
    return tuple(int(a + (b - a) * t) for a, b in zip(couleur, cible))


def ecrire_fichier(nom, lignes):
    """Ecrit un petit fichier texte dans DOSSIER (sans jamais planter)."""
    try:
        with open(os.path.join(DOSSIER_DONNEES, nom), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(lignes) + "\n")
    except OSError:
        pass


# ============================================================
# 2 - OUTILS DE DESSIN
# ============================================================

@lru_cache(maxsize=64)
def fonte(taille, gras):
    nom = "DejaVuSans-Bold.ttf" if gras else "DejaVuSans.ttf"
    chemin = os.path.join(DOSSIER, "fonts", nom)
    try:
        return pygame.font.Font(chemin, taille)
    except (OSError, pygame.error):
        return pygame.font.SysFont("Arial", taille, bold=gras)


@lru_cache(maxsize=512)
def surface_texte(message, couleur, largeur_max, taille_max, gras):
    """Texte rendu a la plus grande taille qui tient dans largeur_max."""
    taille = max(10, taille_max)
    while taille > 10 and fonte(taille, gras).size(message)[0] > largeur_max:
        taille -= 2
    return fonte(taille, gras).render(message, True, couleur)


def ecrire(ecran, message, pos, couleur=TEXTE, largeur_max=10 ** 6,
           taille_max=30, ancre="center", gras=False):
    surface = surface_texte(
        str(message), couleur, int(largeur_max), int(taille_max), gras
    )
    rect = surface.get_rect()
    setattr(rect, ancre, (int(pos[0]), int(pos[1])))
    ecran.blit(surface, rect)


def valeur(x):
    """Permet de passer soit une valeur, soit une fonction sans argument."""
    return x() if callable(x) else x


@lru_cache(maxsize=64)
def ombre(largeur, hauteur, rayon):
    surface = pygame.Surface((largeur, hauteur), pygame.SRCALPHA)
    pygame.draw.rect(
        surface, (0, 0, 0, 90), surface.get_rect(), border_radius=rayon
    )
    return surface


@lru_cache(maxsize=16)
def voile(largeur, hauteur, rayon):
    surface = pygame.Surface((largeur, hauteur), pygame.SRCALPHA)
    pygame.draw.rect(
        surface, (8, 10, 18, 165), surface.get_rect(), border_radius=rayon
    )
    return surface


def fond_degrade(largeur, hauteur):
    surface = pygame.Surface((largeur, hauteur))
    for y in range(hauteur):
        couleur = melanger(FOND_HAUT, FOND_BAS, y / max(1, hauteur - 1))
        pygame.draw.line(surface, couleur, (0, y), (largeur, y))
    return surface


def carte(ecran, rect, fond=CARTE, bord=CARTE_BORD):
    rayon = max(10, min(rect.h // 8, 30))
    ecran.blit(
        ombre(rect.w, rect.h, rayon), (rect.x, rect.y + max(3, rect.h // 60))
    )
    pygame.draw.rect(ecran, fond, rect, border_radius=rayon)
    pygame.draw.rect(ecran, bord, rect, width=2, border_radius=rayon)


def pastille(ecran, rect, message, actif, taille_max):
    """Petite etiquette arrondie (active = jaune, inactive = sombre)."""
    rayon = rect.h // 2
    if actif:
        pygame.draw.rect(ecran, JAUNE, rect, border_radius=rayon)
        couleur_texte = NOIR
    else:
        pygame.draw.rect(ecran, CHAMP, rect, border_radius=rayon)
        pygame.draw.rect(ecran, CARTE_BORD, rect, width=2,
                         border_radius=rayon)
        couleur_texte = TEXTE_DOUX
    ecrire(ecran, message, rect.center, couleur_texte,
           rect.w * 0.9, taille_max, gras=actif)


def dessiner_icone(ecran, nom, centre, taille, couleur):
    """Icones vectorielles : pause, play, prec, suiv."""
    cx, cy = centre
    t = taille
    h = t / 2

    def pts(*points):
        return [(int(x), int(y)) for x, y in points]

    if nom == "pause":
        for dx in (-0.36, 0.06):
            pygame.draw.rect(
                ecran, couleur,
                (int(cx + dx * t), int(cy - h), max(2, int(0.30 * t)),
                 int(t)),
                border_radius=3,
            )
    elif nom == "play":
        pygame.draw.polygon(ecran, couleur, pts(
            (cx - 0.30 * t, cy - h), (cx - 0.30 * t, cy + h),
            (cx + 0.50 * t, cy),
        ))
    elif nom == "prec":
        pygame.draw.rect(
            ecran, couleur,
            (int(cx - 0.50 * t), int(cy - h), max(2, int(0.16 * t)),
             int(t)),
            border_radius=2,
        )
        pygame.draw.polygon(ecran, couleur, pts(
            (cx + 0.45 * t, cy - h), (cx + 0.45 * t, cy + h),
            (cx - 0.28 * t, cy),
        ))
    elif nom == "suiv":
        pygame.draw.rect(
            ecran, couleur,
            (int(cx + 0.34 * t), int(cy - h), max(2, int(0.16 * t)),
             int(t)),
            border_radius=2,
        )
        pygame.draw.polygon(ecran, couleur, pts(
            (cx - 0.45 * t, cy - h), (cx - 0.45 * t, cy + h),
            (cx + 0.28 * t, cy),
        ))


class Bouton:
    """Un bouton : le meme rectangle sert a dessiner et a detecter le clic."""

    def __init__(self, rect, label, action, couleur=ACCENT,
                 couleur_texte=TEXTE, repeter=False, icone=None,
                 case=None, bordure=None, detail=None):
        self.rect = rect
        self.label = label          # texte ou fonction -> texte
        self.action = action
        self.couleur = couleur      # couleur ou fonction -> couleur
        self.couleur_texte = couleur_texte
        self.repeter = repeter      # repetition si on maintient le doigt
        self.icone = icone          # nom d'icone ou fonction -> nom
        self.case = case            # None, ou fonction -> coche (bool)
        self.bordure = bordure      # None (auto) ou couleur / fonction
        self.detail = detail        # texte a droite (puces), ou None

    def dessiner(self, ecran, appuye=False):
        rect = self.rect
        couleur = valeur(self.couleur)
        rayon = max(8, min(rect.h // 3, 24))

        if appuye:
            rect = rect.move(0, max(2, rect.h // 20))
            couleur = melanger(couleur, NOIR, 0.25)
        else:
            ecran.blit(
                ombre(rect.w, rect.h, rayon),
                (rect.x, rect.y + max(3, rect.h // 14)),
            )

        pygame.draw.rect(ecran, couleur, rect, border_radius=rayon)
        bordure = (
            valeur(self.bordure) if self.bordure is not None
            else melanger(couleur, BLANC, 0.20)
        )
        pygame.draw.rect(ecran, bordure, rect, width=2, border_radius=rayon)

        couleur_texte = valeur(self.couleur_texte)

        if self.case is not None:
            self._dessiner_puce(ecran, rect, couleur_texte)
        elif self.icone is not None:
            dessiner_icone(
                ecran, valeur(self.icone), rect.center,
                rect.h * 0.42, couleur_texte,
            )
        else:
            ecrire(
                ecran, valeur(self.label), rect.center, couleur_texte,
                rect.w * 0.9, rect.h * 0.50, gras=True,
            )

    def _dessiner_puce(self, ecran, rect, couleur_texte):
        coche = bool(valeur(self.case))
        cote = int(rect.h * 0.52)
        bx = rect.x + int(rect.h * 0.28)
        by = rect.centery - cote // 2
        case = pygame.Rect(bx, by, cote, cote)

        if coche:
            pygame.draw.rect(ecran, VERT, case, border_radius=5)
            pygame.draw.lines(
                ecran, NOIR, False,
                [
                    (bx + int(cote * 0.22), by + int(cote * 0.54)),
                    (bx + int(cote * 0.42), by + int(cote * 0.74)),
                    (bx + int(cote * 0.78), by + int(cote * 0.28)),
                ],
                max(2, cote // 8),
            )
        else:
            pygame.draw.rect(ecran, TEXTE_DOUX, case, width=2,
                             border_radius=5)

        x_texte = bx + cote + int(rect.h * 0.25)
        droite = rect.right - rect.h * 0.20
        detail = valeur(self.detail) if self.detail is not None else ""
        largeur_libre = droite - x_texte

        if detail:
            largeur_detail = largeur_libre * 0.58
            ecrire(
                ecran, detail, (droite, rect.centery),
                TEXTE if coche else TEXTE_DOUX, largeur_detail,
                rect.h * 0.40, ancre="midright",
            )
            largeur_libre -= largeur_detail + rect.h * 0.15

        ecrire(
            ecran, valeur(self.label), (x_texte, rect.centery),
            couleur_texte, largeur_libre,
            rect.h * 0.50, ancre="midleft", gras=coche,
        )


# ============================================================
# 3 - RESSOURCES (images et sons)
# ============================================================

def trouver_fichier(relatif):
    """Chemin complet, en tolerant .PNG/.png et .ogg/.OGG."""
    chemin = os.path.join(DOSSIER, relatif)
    if os.path.isfile(chemin):
        return chemin
    racine, ext = os.path.splitext(chemin)
    for variante in (ext.lower(), ext.upper()):
        if os.path.isfile(racine + variante):
            return racine + variante
    return chemin


class Ressources:
    """Images chargees au demarrage ; sons charges a la demande.

    Charger les 68 sons d'un coup ralentit le lancement et consomme de la
    memoire sur telephone : on ne charge que ceux qui servent.
    """

    def __init__(self):
        self.images = []
        self.erreurs = []
        self._sons = {}
        self._sons_nom = {}
        self._images_nom = {}

    def son_nom(self, nom, phase):
        cle = (nom, phase)
        if cle not in self._sons_nom:
            self._sons_nom[cle] = self._charger_son(
                f"SonsAccords/{nom}_{phase}.ogg")
        return self._sons_nom[cle]

    def image_nom(self, nom):
        if nom not in self._images_nom:
            self._images_nom[nom] = self._image(
                f"ImagesAccords/{nom}_D.PNG")
        return self._images_nom[nom]

    def charger(self):
        for nom in ACCORDS:
            self.images.append(self._image(f"ImagesAccords/{nom}_D.PNG"))
        if self.erreurs:
            self._ecrire_diagnostic()

    def _ecrire_diagnostic(self):
        ecrire_fichier(
            "diagnostic.txt",
            ["ERREURS DE CHARGEMENT", "=====================", "",
             f"Dossier utilise : {DOSSIER}", ""] + self.erreurs,
        )

    def son(self, index, phase):
        """Son de l'accord `index` ; phase 'A' (corde par corde) ou 'G'."""
        cle = (index, phase)
        if cle not in self._sons:
            relatif = f"SonsAccords/{ACCORDS[index]}_{phase}.ogg"
            self._sons[cle] = self._charger_son(relatif)
        return self._sons[cle]

    def precharger(self, index):
        """Charge a l'avance les deux sons d'un accord (anti-saccade)."""
        self.son(index, "A")
        self.son(index, "G")

    def _image(self, relatif):
        chemin = trouver_fichier(relatif)
        try:
            # Les PNG sont opaques : convert() est plus rapide que
            # convert_alpha() a l'affichage.
            return pygame.image.load(chemin).convert()
        except Exception as erreur:
            self.erreurs.append(f"Image : {chemin} -> {erreur!r}")
            return None

    def _charger_son(self, relatif):
        chemin = trouver_fichier(relatif)
        try:
            return pygame.mixer.Sound(chemin)
        except Exception as erreur:
            self.erreurs.append(f"Son : {chemin} -> {erreur!r}")
            self._ecrire_diagnostic()
            return None


# ============================================================
# 4 - REGLAGES (sauvegardes sur disque)
# ============================================================

class Reglages:

    def __init__(self):
        self.temps_entre_sons = 4   # secondes entre le 1er et le 2e son
        self.intervalle = 4         # secondes avant l'accord suivant
        self.nombre_sequences = 25
        self.masquer_nom = False    # mode revision
        self.actifs = [True] * len(ACCORDS)
        self._charger()

    @property
    def _chemin(self):
        return os.path.join(DOSSIER_DONNEES, "reglages.json")

    def ajuster(self, cle, delta):
        mini, maxi = LIMITES[cle]
        setattr(self, cle, clamp(getattr(self, cle) + delta, mini, maxi))

    def nb_actifs(self):
        return sum(self.actifs)

    def _charger(self):
        try:
            with open(self._chemin, encoding="utf-8") as f:
                donnees = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(donnees, dict):
            return

        for cle, (mini, maxi) in LIMITES.items():
            v = donnees.get(cle)
            if isinstance(v, int) and not isinstance(v, bool):
                setattr(self, cle, clamp(v, mini, maxi))

        self.masquer_nom = bool(donnees.get("masquer_nom", False))

        # On memorise les accords desactives : ainsi un accord ajoute
        # plus tard au programme est actif par defaut.
        noms = donnees.get("accords_desactives")
        if isinstance(noms, list):
            actifs = [nom not in noms for nom in ACCORDS]
            if any(actifs):
                self.actifs = actifs

    def sauver(self):
        donnees = {
            "temps_entre_sons": self.temps_entre_sons,
            "intervalle": self.intervalle,
            "nombre_sequences": self.nombre_sequences,
            "masquer_nom": self.masquer_nom,
            "accords_desactives": [
                nom for nom, actif in zip(ACCORDS, self.actifs)
                if not actif
            ],
        }
        try:
            with open(self._chemin, "w", encoding="utf-8") as f:
                json.dump(donnees, f, ensure_ascii=False, indent=2)
        except OSError:
            pass


# ============================================================
# 5 - TIRAGE ALEATOIRE EQUILIBRE
# ============================================================

def generer_sequence(disponibles, longueur):
    """
    Tirage "en sac melange" : on melange tous les accords choisis, on les
    sert, puis on recommence. Chaque accord sort donc a peu pres autant
    de fois, et jamais deux fois de suite (meme entre deux sacs).
    """
    sequence = []
    while len(sequence) < longueur:
        sac = list(disponibles)
        random.shuffle(sac)
        if len(sac) > 1 and sequence and sac[0] == sequence[-1]:
            sac[0], sac[-1] = sac[-1], sac[0]
        sequence.extend(sac)
    return sequence[:longueur]


# ============================================================
# 6 - LECTEUR (machine a etats : arret / lecture / pause / termine)
# ============================================================

class Lecteur:

    def __init__(self, ressources, reglages):
        self.res = ressources
        self.reg = reglages
        self.etat = "arret"
        self.sequence = []
        self.position = 0
        self.phase = "A"            # "A" = corde par corde, "G" = toutes
        self.echeance = 0           # instant (ms) de la prochaine action
        self.duree_attente = 1
        self.decalage = 0           # ms deja ecoulees dans l'accord
        self.reste = 0              # ms restantes (pendant la pause)
        self.debut_accord = 0       # instant (ms) d'affichage de l'accord

    @property
    def accord(self):
        return self.sequence[self.position]

    @property
    def total_accord_ms(self):
        return max(
            1, (self.reg.temps_entre_sons + self.reg.intervalle) * 1000
        )

    # ---------- sons ----------

    @staticmethod
    def _jouer(son):
        if pygame.mixer.get_init():
            pygame.mixer.stop()
            if son is not None:
                son.play()

    def _precharger_suivant(self):
        if self.position + 1 < len(self.sequence):
            self.res.precharger(self.sequence[self.position + 1])

    def _armer(self, duree_ms):
        self.duree_attente = max(1, duree_ms)
        self.echeance = pygame.time.get_ticks() + duree_ms

    # ---------- commandes ----------

    def demarrer(self):
        disponibles = [i for i, a in enumerate(self.reg.actifs) if a]
        if not disponibles:
            return False
        self.sequence = generer_sequence(
            disponibles, self.reg.nombre_sequences
        )
        self.position = 0
        self._lancer_accord()
        return True

    def arreter(self):
        if pygame.mixer.get_init():
            pygame.mixer.stop()
        self.etat = "arret"

    def suivant(self):
        if self.etat not in ("lecture", "pause"):
            return
        self.position += 1
        if self.position >= len(self.sequence):
            self.position = len(self.sequence) - 1
            if pygame.mixer.get_init():
                pygame.mixer.stop()
            self.etat = "termine"
        else:
            self._lancer_accord()

    def precedent(self):
        if self.etat not in ("lecture", "pause"):
            return
        self.position = max(0, self.position - 1)
        self._lancer_accord()

    def pause(self):
        if self.etat != "lecture":
            return
        self.reste = max(0, self.echeance - pygame.time.get_ticks())
        if pygame.mixer.get_init():
            pygame.mixer.pause()
        self.etat = "pause"

    def reprise(self):
        if self.etat != "pause":
            return
        self.echeance = pygame.time.get_ticks() + self.reste
        if pygame.mixer.get_init():
            pygame.mixer.unpause()
        self.etat = "lecture"

    def basculer_pause(self):
        if self.etat == "lecture":
            self.pause()
        elif self.etat == "pause":
            self.reprise()

    # ---------- deroulement ----------

    def _lancer_accord(self):
        self.phase = "A"
        self.decalage = 0
        self.debut_accord = pygame.time.get_ticks()
        self._jouer(self.res.son(self.accord, "A"))
        self._precharger_suivant()
        self._armer(self.reg.temps_entre_sons * 1000)
        self.etat = "lecture"

    def mettre_a_jour(self):
        if self.etat != "lecture":
            return
        if pygame.time.get_ticks() < self.echeance:
            return

        if self.phase == "A":
            self.phase = "G"
            self.decalage = self.reg.temps_entre_sons * 1000
            self._jouer(self.res.son(self.accord, "G"))
            self._armer(self.reg.intervalle * 1000)
        else:
            self.suivant()

    def progression(self):
        """Avancement 0..1 dans l'accord courant."""
        if self.etat == "pause":
            restant = self.reste
        elif self.etat == "lecture":
            restant = max(0, self.echeance - pygame.time.get_ticks())
        else:
            return 0.0
        ecoule = self.decalage + (self.duree_attente - restant)
        return clamp(ecoule / self.total_accord_ms, 0.0, 1.0)

    def secondes_restantes(self):
        """Secondes avant l'accord suivant (arrondi au-dessus)."""
        restant_ms = self.total_accord_ms * (1.0 - self.progression())
        return int(math.ceil(restant_ms / 1000.0))


# ============================================================
# 7 - APPLICATION (ecrans, boutons, boucle principale)
# ============================================================

class Application:

    def __init__(self):
        pygame.init()
        try:
            pygame.mixer.pre_init(44100, -16, 2, 1024)
            pygame.mixer.init()
        except pygame.error as erreur:
            print("Audio indisponible :", erreur)

        self._init_android()
        if EST_ANDROID:
            self.ecran = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            info = pygame.display.Info()
            self.ecran = pygame.display.set_mode(
                (info.current_w, info.current_h), pygame.FULLSCREEN
            )
        self.L, self.H = self.ecran.get_size()
        pygame.display.set_caption(NOM_APPLI)
        self.horloge = pygame.time.Clock()
        self.fond = fond_degrade(self.L, self.H)

        self.res = Ressources()
        self.res.charger()
        self.reg = Reglages()
        self.lecteur = Lecteur(self.res, self.reg)

        self.page = "reglages"          # "reglages" (accueil), "jeu", "biblio"
        self.biblio_sel = PREMIER_ACCORD  # ligne choisie dans la bibliotheque
        self.biblio_defil = 0.0         # defilement de la liste (pixels)
        self.biblio_appui = None        # (y_depart, defil_depart, a_bouge)
        self.onglet = 0                 # famille d'accords affichee
        self.en_marche = True
        self.cache_images = {}
        self.cache_biblio = {}
        self.biblio_suite = None        # instant (ms) du 2e son

        # Bouton maintenu (pour la repetition des +/-)
        self.bouton_appuye = None
        self.prochaine_repetition = 0
        self.nb_repetitions = 0

        self._construire_boutons()

    # ---------- Android ----------

    def _init_android(self):
        """Bouton Retour -> Echap, et ecran maintenu allume."""
        self.android = None
        if not EST_ANDROID:
            return
        try:
            import android
            self.android = android
            try:
                android.map_key(android.KEYCODE_BACK, pygame.K_ESCAPE)
            except Exception:
                pass
        except ImportError:
            return
        try:
            from jnius import autoclass
            from android.runnable import run_on_ui_thread

            @run_on_ui_thread
            def garder_ecran_allume():
                activite = autoclass("org.kivy.android.PythonActivity")
                fenetre = activite.mActivity.getWindow()
                fenetre.addFlags(128)   # FLAG_KEEP_SCREEN_ON

            garder_ecran_allume()
        except Exception:
            pass

    # ---------- geometrie ----------

    def r(self, x, y, w, h):
        """Rectangle a partir de fractions de l'ecran."""
        return pygame.Rect(
            int(self.L * x), int(self.H * y),
            int(self.L * w), int(self.H * h),
        )

    # ---------- actions ----------

    def action_demarrer(self):
        if self.lecteur.demarrer():
            self.reg.sauver()
            self.page = "jeu"

    def action_reglages(self):
        self.lecteur.arreter()
        self.reg.sauver()
        self.page = "reglages"

    def action_quitter(self):
        self.en_marche = False

    def action_biblio(self):
        self.reg.sauver()
        self.page = "biblio"
        self._biblio_sequence()

    def action_accueil_biblio(self):
        self.biblio_suite = None
        if pygame.mixer.get_init():
            pygame.mixer.stop()
        self.page = "reglages"

    def _biblio_sequence(self):
        """Corde par corde, puis (apres un temps) toutes les cordes."""
        self._biblio_jouer("A")
        self.biblio_suite = pygame.time.get_ticks() + DELAI_BIBLIO_MS

    def _biblio_suite_maj(self):
        if (self.page == "biblio" and self.biblio_suite is not None
                and pygame.time.get_ticks() >= self.biblio_suite):
            self._biblio_jouer("G")     # remet biblio_suite a None

    def _biblio_jouer(self, phase):
        """Joue le son 'A' (corde par corde) ou 'G' (toutes) de l'accord."""
        self.biblio_suite = None
        if pygame.mixer.get_init():
            pygame.mixer.stop()
            son = self.res.son_nom(BIBLIO[self.biblio_sel][1], phase)
            if son is not None:
                son.play()

    def _biblio_choisir(self, index):
        self.biblio_sel = index
        self._biblio_sequence()

    def _fabrique_ajusteur(self, cle, signe):
        def action(mult=1):
            self.reg.ajuster(cle, signe * mult)
        return action

    def _fabrique_bascule_accord(self, index):
        def action():
            self.reg.actifs[index] = not self.reg.actifs[index]
        return action

    def _tout_cocher(self, etat):
        def action():
            self.reg.actifs[:] = [etat] * len(ACCORDS)
        return action

    def _fabrique_onglet(self, g):
        def action():
            self.onglet = g
        return action

    def _compte_groupe(self, g):
        """Texte 'actifs/total' d'une famille d'accords."""
        indices = [i for i in range(len(ACCORDS)) if GROUPE_DE[i] == g]
        actifs = sum(1 for i in indices if self.reg.actifs[i])
        return f"{actifs}/{len(indices)}"

    def _basculer_revision(self):
        self.reg.masquer_nom = not self.reg.masquer_nom

    # ---------- construction des boutons ----------

    def _construire_boutons(self):
        r = self.r

        # --- ecran des reglages ---
        b = []
        self.lignes_reglages = [
            ("Temps entre sons", "temps_entre_sons", 0.120, " s"),
            ("Intervalle accords", "intervalle", 0.190, " s"),
            ("Nombre de séquences", "nombre_sequences", 0.260, ""),
        ]
        for _, cle, y, _ in self.lignes_reglages:
            b.append(Bouton(r(0.50, y, 0.13, 0.055), "-",
                            self._fabrique_ajusteur(cle, -1),
                            GRIS, repeter=True))
            b.append(Bouton(r(0.81, y, 0.13, 0.055), "+",
                            self._fabrique_ajusteur(cle, +1),
                            GRIS, repeter=True))

        b.append(Bouton(
            r(0.50, 0.330, 0.44, 0.055),
            lambda: "NOM CACHÉ AU 1er SON" if self.reg.masquer_nom
            else "TOUT VISIBLE",
            self._basculer_revision,
            lambda: JAUNE if self.reg.masquer_nom else GRIS,
            couleur_texte=lambda: NOIR if self.reg.masquer_nom else TEXTE,
        ))

        # Onglets par famille d'accords
        largeur_onglet = (0.88 - 0.012 * (len(GROUPES) - 1)) / len(GROUPES)
        for g, nom_groupe in enumerate(GROUPES):
            b.append(Bouton(
                r(0.06 + g * (largeur_onglet + 0.012), 0.468,
                  largeur_onglet, 0.045),
                (lambda g=g, nom_groupe=nom_groupe:
                 f"{nom_groupe} {self._compte_groupe(g)}"),
                self._fabrique_onglet(g),
                (lambda g=g: ACCENT if self.onglet == g else CHAMP),
                couleur_texte=(
                    lambda g=g: TEXTE if self.onglet == g else TEXTE_DOUX
                ),
                bordure=(
                    lambda g=g: BLANC if self.onglet == g else CARTE_BORD
                ),
            ))

        # Puces des accords : une grille par famille (2 colonnes)
        self.puces = []
        haut, hauteur_grille = 0.530, 0.270
        ecart = 0.015
        largeur = (0.88 - ecart) / 2
        for g in range(len(GROUPES)):
            indices = [i for i in range(len(ACCORDS)) if GROUPE_DE[i] == g]
            lignes = -(-len(indices) // 2)
            pas = min(0.070, hauteur_grille / max(1, lignes))
            puces = []
            for k, i in enumerate(indices):
                ligne, colonne = divmod(k, 2)
                puces.append(Bouton(
                    r(0.06 + colonne * (largeur + ecart),
                      haut + ligne * pas, largeur, pas * 0.86),
                    ACCORDS[i].split(" - ")[0],
                    self._fabrique_bascule_accord(i),
                    (lambda i=i:
                     BLEU_PUCE if self.reg.actifs[i] else CHAMP),
                    couleur_texte=(
                        lambda i=i:
                        TEXTE if self.reg.actifs[i] else TEXTE_DOUX
                    ),
                    case=(lambda i=i: self.reg.actifs[i]),
                    bordure=(
                        lambda i=i:
                        ACCENT if self.reg.actifs[i] else CARTE_BORD
                    ),
                    detail=TEXTE_FR[i],
                ))
            self.puces.append(puces)

        y = 0.835
        b.append(Bouton(r(0.04, y, 0.27, 0.07), "TOUS",
                        self._tout_cocher(True), GRIS))
        b.append(Bouton(r(0.365, y, 0.27, 0.07), "AUCUN",
                        self._tout_cocher(False), GRIS))
        b.append(Bouton(
            r(0.69, y, 0.27, 0.07), "DÉMARRER", self.action_demarrer,
            lambda: VERT if self.reg.nb_actifs() else GRIS,
            couleur_texte=lambda: NOIR if self.reg.nb_actifs() else TEXTE_DOUX,
        ))
        b.append(Bouton(r(0.04, 0.920, 0.56, 0.055), "BIBLIOTHÈQUE",
                        self.action_biblio, ACCENT))
        b.append(Bouton(r(0.64, 0.920, 0.32, 0.055), "QUITTER",
                        self.action_quitter, ROUGE))
        self.boutons_reglages = b

        # --- ecran de jeu ---
        self.boutons_jeu = [
            Bouton(r(0.04, 0.83, 0.26, 0.075), "", self.lecteur.precedent,
                   GRIS, icone="prec"),
            Bouton(r(0.37, 0.83, 0.26, 0.075), "",
                   self.lecteur.basculer_pause, ACCENT,
                   icone=lambda: "pause" if self.lecteur.etat == "lecture"
                   else "play"),
            Bouton(r(0.70, 0.83, 0.26, 0.075), "", self.lecteur.suivant,
                   GRIS, icone="suiv"),
            Bouton(r(0.04, 0.918, 0.44, 0.055), "REPARTIR",
                   self.action_demarrer, GRIS),
            Bouton(r(0.52, 0.918, 0.44, 0.055), "RETOUR AU MENU",
                   self.action_reglages, ROUGE),
        ]

        # --- ecran de fin de sequence ---
        self.boutons_fin = [
            Bouton(r(0.08, 0.62, 0.38, 0.09), "REPARTIR",
                   self.action_demarrer, ACCENT),
            Bouton(r(0.54, 0.62, 0.38, 0.09), "RETOUR AU MENU",
                   self.action_reglages, ROUGE),
        ]

        # --- bibliotheque de tous les accords ---
        self.zone_liste = r(0.03, 0.085, 0.42, 0.815)
        self.haut_ligne = int(self.H * 0.066)
        self.boutons_biblio = [
            Bouton(r(0.48, 0.705, 0.49, 0.062), "▶ Corde par corde",
                   lambda: self._biblio_jouer("A"), ACCENT),
            Bouton(r(0.48, 0.780, 0.49, 0.062), "▶ Toutes cordes",
                   lambda: self._biblio_jouer("G"), ACCENT),
            Bouton(r(0.04, 0.920, 0.92, 0.055), "RETOUR AU MENU",
                   self.action_accueil_biblio, GRIS),
        ]

    def boutons_actifs(self):
        if self.page == "reglages":
            return self.boutons_reglages + self.puces[self.onglet]
        if self.page == "biblio":
            return self.boutons_biblio
        if self.lecteur.etat == "termine":
            return self.boutons_fin
        return self.boutons_jeu

    # ---------- evenements ----------

    def traiter_evenement(self, evt):
        if evt.type == pygame.QUIT:
            self.en_marche = False

        elif evt.type == pygame.MOUSEBUTTONDOWN and evt.button == 1:
            self._appui(evt.pos)

        elif evt.type == pygame.MOUSEBUTTONUP and evt.button == 1:
            self.bouton_appuye = None
            self._fin_appui_liste(evt.pos)

        elif evt.type == pygame.MOUSEMOTION:
            self._glisser_liste(evt.pos)

        elif evt.type == getattr(pygame, "MOUSEWHEEL", -1):
            if self.page == "biblio":
                self._defiler(self.biblio_defil - evt.y * self.haut_ligne)

        elif evt.type == pygame.KEYDOWN:
            self._touche(evt.key)

        elif evt.type in (
            getattr(pygame, "APP_WILLENTERBACKGROUND", -1),
            getattr(pygame, "WINDOWFOCUSLOST", -1),
        ):
            # L'appli passe en arriere-plan : on met en pause
            self.lecteur.pause()
            self.reg.sauver()

    def _defiler(self, valeur_defil):
        maxi = max(0, len(BIBLIO) * self.haut_ligne - self.zone_liste.h + 20)
        self.biblio_defil = clamp(valeur_defil, 0, maxi)

    def _glisser_liste(self, pos):
        if self.page != "biblio" or self.biblio_appui is None:
            return
        y0, defil0, _ = self.biblio_appui
        deplacement = y0 - pos[1]
        if abs(deplacement) > 12 or self.biblio_appui[2]:
            self.biblio_appui = (y0, defil0, True)
            self._defiler(defil0 + deplacement)

    def _fin_appui_liste(self, pos):
        """Relache : si le doigt n'a pas glisse, c'est une selection."""
        appui, self.biblio_appui = self.biblio_appui, None
        if self.page != "biblio" or appui is None or appui[2]:
            return
        if self.zone_liste.collidepoint(pos):
            index = int((pos[1] - self.zone_liste.y - 10
                         + self.biblio_defil) // self.haut_ligne)
            if 0 <= index < len(BIBLIO) and BIBLIO[index][0] == "accord":
                self._biblio_choisir(index)

    def _appui(self, pos):
        if self.page == "biblio" and self.zone_liste.collidepoint(pos):
            self.biblio_appui = (pos[1], self.biblio_defil, False)
            return
        for bouton in self.boutons_actifs():
            if bouton.rect.collidepoint(pos):
                bouton.action()
                self.bouton_appuye = bouton
                self.nb_repetitions = 0
                self.prochaine_repetition = pygame.time.get_ticks() + 400
                return

    def _touche(self, touche):
        retour = getattr(pygame, "K_AC_BACK", pygame.K_ESCAPE)
        if touche in (pygame.K_ESCAPE, retour):
            if self.page == "jeu":
                self.action_reglages()
            elif self.page == "biblio":
                self.action_accueil_biblio()
            else:
                self.action_quitter()
        elif self.page == "jeu":
            if touche == pygame.K_SPACE:
                self.lecteur.basculer_pause()
            elif touche == pygame.K_RIGHT:
                self.lecteur.suivant()
            elif touche == pygame.K_LEFT:
                self.lecteur.precedent()

    def _repetition(self):
        """Repetition acceleree quand on maintient un bouton +/-."""
        bouton = self.bouton_appuye
        if bouton is None or not bouton.repeter:
            return
        maintenant = pygame.time.get_ticks()
        if maintenant >= self.prochaine_repetition:
            self.nb_repetitions += 1
            bouton.action(1 if self.nb_repetitions < 10 else 5)
            self.prochaine_repetition = maintenant + 90

    # ---------- affichage : reglages ----------

    def dessiner_reglages(self):
        ecran, L, H = self.ecran, self.L, self.H

        ecrire(ecran, "ACCORDS DE GUITARE", (L // 2, H * 0.045),
               JAUNE, L * 0.9, H * 0.045, gras=True)

        # Carte "rythme"
        carte(ecran, self.r(0.03, 0.095, 0.94, 0.315))

        for label, cle, y, unite in self.lignes_reglages:
            centre_y = H * (y + 0.0275)
            ecrire(ecran, label, (L * 0.06, centre_y), TEXTE,
                   L * 0.42, H * 0.03, ancre="midleft")
            champ = self.r(0.635, y, 0.165, 0.055)
            pygame.draw.rect(ecran, CHAMP, champ,
                             border_radius=champ.h // 3)
            ecrire(ecran, f"{getattr(self.reg, cle)}{unite}",
                   champ.center, VERT, champ.w * 0.9, H * 0.035,
                   gras=True)

        ecrire(ecran, "Mode révision", (L * 0.06, H * (0.330 + 0.0275)),
               TEXTE, L * 0.42, H * 0.03, ancre="midleft")

        # Carte "choix des accords"
        carte(ecran, self.r(0.03, 0.425, 0.94, 0.385))
        ecrire(
            ecran,
            f"CHOIX DES ACCORDS   {self.reg.nb_actifs()} / {len(ACCORDS)}",
            (L // 2, H * 0.445), JAUNE, L * 0.86, H * 0.026, gras=True,
        )

        for bouton in self.boutons_actifs():
            bouton.dessiner(ecran, bouton is self.bouton_appuye)

        if self.res.erreurs:
            ecrire(
                ecran,
                f"{len(self.res.erreurs)} fichier(s) introuvable(s) "
                "- voir diagnostic.txt",
                (L // 2, H * 0.988), ROUGE, L * 0.92, H * 0.018,
            )

    # ---------- affichage : jeu ----------

    def image_ajustee(self, index, taille_zone):
        """Image mise a l'echelle une seule fois, puis gardee en cache."""
        cle = (index, taille_zone)
        if cle not in self.cache_images:
            image = self.res.images[index]
            facteur = min(
                taille_zone[0] / image.get_width(),
                taille_zone[1] / image.get_height(),
            )
            taille = (
                max(1, int(image.get_width() * facteur)),
                max(1, int(image.get_height() * facteur)),
            )
            self.cache_images[cle] = pygame.transform.smoothscale(
                image, taille
            )
        return self.cache_images[cle]

    def dessiner_jeu(self):
        ecran, L, H = self.ecran, self.L, self.H
        lecteur = self.lecteur
        maintenant = pygame.time.get_ticks()

        cache = self.reg.masquer_nom and lecteur.phase == "A"

        # Avancement de la sequence (fine barre en haut)
        total = max(1, len(lecteur.sequence))
        haut = self.r(0.06, 0.012, 0.88, 0.006)
        pygame.draw.rect(ecran, CHAMP, haut, border_radius=haut.h // 2)
        plein = haut.copy()
        plein.w = int(haut.w * (lecteur.position + 1) / total)
        if plein.w > 0:
            pygame.draw.rect(ecran, ACCENT, plein,
                             border_radius=haut.h // 2)

        ecrire(
            ecran, f"Accord {lecteur.position + 1} / {total}",
            (L // 2, H * 0.043), TEXTE_DOUX, L * 0.9, H * 0.026,
        )

        # Nom : lettre anglo-saxonne en grand, nom francais dessous
        principal = ACCORDS[lecteur.accord].split(" - ")[0]
        secondaire = TEXTE_FR[lecteur.accord]
        if cache:
            principal, secondaire = "???", ""
        ecrire(ecran, principal, (L // 2, H * 0.112), VERT,
               L * 0.9, H * 0.085, gras=True)
        if secondaire:
            ecrire(ecran, secondaire, (L // 2, H * 0.170), JAUNE,
                   L * 0.9, H * 0.036, gras=True)

        # Carte de l'image
        zone = self.r(0.05, 0.205, 0.90, 0.495)
        carte(ecran, zone)
        interieur = zone.inflate(-int(L * 0.04), -int(H * 0.03))

        if cache:
            ecrire(ecran, "?", zone.center, GRIS, zone.w, H * 0.25,
                   gras=True)
        elif self.res.images[lecteur.accord] is None:
            ecrire(ecran, "IMAGE INDISPONIBLE", zone.center,
                   ROUGE, zone.w * 0.9, H * 0.04, gras=True)
        else:
            image = self.image_ajustee(lecteur.accord, interieur.size)
            # Apparition en fondu au debut de chaque accord
            ecoule = maintenant - lecteur.debut_accord
            image.set_alpha(
                int(255 * clamp(ecoule / DUREE_FONDU_MS, 0.0, 1.0))
            )
            ecran.blit(image, image.get_rect(center=zone.center))

        if lecteur.etat == "pause":
            rayon = max(10, min(zone.h // 8, 30))
            ecran.blit(voile(zone.w, zone.h, rayon), zone.topleft)
            ecrire(ecran, "PAUSE", zone.center, JAUNE,
                   zone.w * 0.8, H * 0.09, gras=True)

        # Pastilles des deux sons
        ecrire_phase = lecteur.phase
        pastille(ecran, self.r(0.06, 0.716, 0.43, 0.04),
                 "1  Corde par corde", ecrire_phase == "A", H * 0.022)
        pastille(ecran, self.r(0.51, 0.716, 0.43, 0.04),
                 "2  Toutes les cordes", ecrire_phase == "G", H * 0.022)

        # Barre de progression avec repere entre les deux sons
        fond = self.r(0.06, 0.770, 0.88, 0.014)
        rayon = fond.h // 2
        pygame.draw.rect(ecran, CHAMP, fond, border_radius=rayon)
        rempli = fond.copy()
        rempli.w = int(fond.w * lecteur.progression())
        if rempli.w > 0:
            pygame.draw.rect(ecran, VERT, rempli, border_radius=rayon)
        repere_x = fond.x + int(
            fond.w * self.reg.temps_entre_sons / lecteur.total_accord_ms
            * 1000
        )
        pygame.draw.line(ecran, TEXTE_DOUX, (repere_x, fond.y - 3),
                         (repere_x, fond.bottom + 3), 2)

        ecrire(ecran, f"{lecteur.secondes_restantes()} s",
               (L // 2, H * 0.805), TEXTE_DOUX, L * 0.5, H * 0.022)

        for bouton in self.boutons_jeu:
            bouton.dessiner(ecran, bouton is self.bouton_appuye)

    def image_biblio(self, nom, taille_zone):
        cle = (nom, taille_zone)
        if cle not in self.cache_biblio:
            image = self.res.image_nom(nom)
            if image is None:
                self.cache_biblio[cle] = None
            else:
                f = min(taille_zone[0] / image.get_width(),
                        taille_zone[1] / image.get_height())
                self.cache_biblio[cle] = pygame.transform.smoothscale(
                    image, (max(1, int(image.get_width() * f)),
                            max(1, int(image.get_height() * f))))
        return self.cache_biblio[cle]

    def dessiner_biblio(self):
        ecran, L, H = self.ecran, self.L, self.H
        ecrire(ecran, "BIBLIOTHÈQUE", (L // 2, H * 0.045), JAUNE,
               L * 0.9, H * 0.04, gras=True)

        # --- liste (a gauche) : lettre + nom francais ---
        zone = self.zone_liste
        carte(ecran, zone)
        ecran.set_clip(zone.inflate(-6, -6))
        for i, item in enumerate(BIBLIO):
            y = zone.y + 10 + i * self.haut_ligne - self.biblio_defil
            if y + self.haut_ligne < zone.y or y > zone.bottom:
                continue
            ligne = pygame.Rect(zone.x + 8, int(y) + 2, zone.w - 16,
                                self.haut_ligne - 6)
            if item[0] == "titre":
                ecrire(ecran, item[1].upper(), ligne.center, JAUNE,
                       ligne.w * 0.9, ligne.h * 0.40, gras=True)
                continue
            choisi = i == self.biblio_sel
            pygame.draw.rect(ecran, BLEU_PUCE if choisi else CHAMP, ligne,
                             border_radius=ligne.h // 4)
            pygame.draw.rect(ecran, ACCENT if choisi else CARTE_BORD,
                             ligne, width=2, border_radius=ligne.h // 4)
            ecrire(ecran, item[2], (ligne.centerx, ligne.y + ligne.h * 0.34),
                   TEXTE if choisi else TEXTE_DOUX, ligne.w * 0.9,
                   ligne.h * 0.42, gras=True)
            ecrire(ecran, item[3], (ligne.centerx, ligne.y + ligne.h * 0.74),
                   JAUNE if choisi else TEXTE_DOUX, ligne.w * 0.92,
                   ligne.h * 0.26)
        ecran.set_clip(None)

        # --- accord choisi (a droite) ---
        _, nom, lettre, fr = BIBLIO[self.biblio_sel]
        cx = int(L * 0.725)
        ecrire(ecran, lettre, (cx, H * 0.115), VERT, L * 0.48, H * 0.07,
               gras=True)
        ecrire(ecran, fr, (cx, H * 0.165), JAUNE, L * 0.48, H * 0.026,
               gras=True)

        carte_image = self.r(0.48, 0.19, 0.49, 0.50)
        carte(ecran, carte_image)
        interieur = carte_image.inflate(-int(L * 0.03), -int(H * 0.02))
        image = self.image_biblio(nom, interieur.size)
        if image is None:
            ecrire(ecran, "IMAGE INDISPONIBLE", carte_image.center, ROUGE,
                   carte_image.w * 0.9, H * 0.03, gras=True)
        else:
            ecran.blit(image, image.get_rect(center=carte_image.center))

        for bouton in self.boutons_biblio:
            bouton.dessiner(ecran, bouton is self.bouton_appuye)

    def dessiner_fin(self):
        ecran, L, H = self.ecran, self.L, self.H

        carte(ecran, self.r(0.08, 0.15, 0.84, 0.42))
        ecrire(ecran, "SÉQUENCE TERMINÉE", (L // 2, H * 0.24),
               VERT, L * 0.8, H * 0.05, gras=True)
        ecrire(ecran, "Bravo !", (L // 2, H * 0.35), JAUNE,
               L * 0.8, H * 0.075, gras=True)
        ecrire(ecran, f"{len(self.lecteur.sequence)} accords joués",
               (L // 2, H * 0.47), TEXTE_DOUX, L * 0.8, H * 0.032)

        for bouton in self.boutons_fin:
            bouton.dessiner(ecran, bouton is self.bouton_appuye)

    def dessiner(self):
        self.ecran.blit(self.fond, (0, 0))
        if self.page == "reglages":
            self.dessiner_reglages()
        elif self.page == "biblio":
            self.dessiner_biblio()
        elif self.lecteur.etat == "termine":
            self.dessiner_fin()
        else:
            self.dessiner_jeu()

    # ---------- boucle principale ----------

    def boucle(self):
        while self.en_marche:
            for evt in pygame.event.get():
                self.traiter_evenement(evt)

            self._repetition()
            self.lecteur.mettre_a_jour()
            self._biblio_suite_maj()
            self.dessiner()
            pygame.display.flip()
            self.horloge.tick(FPS)

    def fermer(self):
        try:
            self.reg.sauver()
            if pygame.mixer.get_init():
                pygame.mixer.stop()
        finally:
            pygame.quit()


# ============================================================
# 8 - POINT D'ENTREE
# ============================================================

def main():
    app = None
    try:
        app = Application()
        app.boucle()
    except Exception:
        # Sur Android on ne voit pas la console : on garde une trace
        ecrire_fichier("erreur.txt", [traceback.format_exc()])
        raise
    finally:
        if app is not None:
            app.fermer()


if __name__ == "__main__":
    main()
    sys.exit(0)
