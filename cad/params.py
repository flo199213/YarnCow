"""Zentrale Maße und Toleranzen (mm). Koordinaten der Baugruppe:
X = nach vorne (Kopf), Y = linke Seite der Kuh, Z = oben, Boden z = 0.
Proportionen nach docs/referenz/original.jpg (Maßstab: mittlerer Ring außen Ø 156)."""
import math

# --- Druck / Toleranzen (Spalt pro Seite) ---
TOL_PRESS = 0.15     # Presspassung
TOL_SLIDE = 0.25     # Steck-/Schiebepassung
TOL_LOOSE = 0.30     # lose Passung
TOL_DOVETAIL = 0.12  # konische Schwalbenschwanzführung Kopf (Endlage)
OVERHANG_MAX = 45.0  # Grad gegen die Senkrechte

# --- Normteile ---
INSERT_D = 4.0           # Ruthex M3 Bohrung
INSERT_L_STD = 5.7
INSERT_L_SHORT = 4.0
SCREW_CLEAR_D = 3.4
CSK_HEAD_D = 6.4         # ISO 10642 M3 (6.0) + Spiel, 90°

# --- Wolle / Fass ---
YARN_D = 110.0
YARN_L = 160.0
ZC = 122.0               # Höhe der Fassachse über Boden
X_REAR = 0.0             # Innenfläche Rückplatte
X_FRONT = 160.0          # Innenfläche Frontplatte
PLATE_T = 8.0
XM = 80.0                # Fassmitte
R_END = 66.0             # Fassradius außen an den Enden (x = XM ± HALF_L)
R_MID = 78.0             # Fassradius außen in der Mitte
HALF_L = 90.0
RING_T = 8.0             # radiale Ringstärke
RING_W = 16.0            # Ringbreite (x)
RING_X = [16.0, 48.0, 80.0, 112.0, 144.0]
RING_CH = 1.2
R_OPEN = 56.0            # Öffnung der Frontplatte (Wolle Ø 110 passt durch)


def r_out(x):
    """Außenradius des Fasses an der Stelle x (Fassform: Mitte größer als Enden)."""
    u = (x - XM) / HALF_L
    return R_END + (R_MID - R_END) * (1.0 - u * u)


def r_in(x):
    return r_out(x) - RING_T


# --- Boden (dünnes Brett; Ringe unten abgeflacht und 3 mm eingelassen) ---
BASE_Z0 = 43.0           # Unterkante (= Oberkante Beine)
BASE_ZT = 55.0           # Oberkante
BASE_HW = 34.0           # halbe Breite
EMB = 3.0


def base_top(x=None):
    return BASE_ZT


# --- Deckbrett (flaches Brett; Ringe oben abgeflacht und 3 mm eingelassen) ---
PLANK_HW = 32.0
PLANK_ZB = 189.0
PLANK_ZT = 204.0
PLANK_X0 = X_REAR - PLATE_T - 10  # hinteres Ende (abgerundet)
PLANK_X1 = X_FRONT + PLATE_T      # vorderes Ende (unter dem Kopf)
YARN_TOP = ZC + YARN_D / 2 + 3.0  # Köcher-Röhrchen dürfen bis hier herunter


def plank_bottom(x=None):
    return PLANK_ZB


# --- Platten ---
FP_A = 68.0              # Frontplatte Superellipse (verdeckt hinter dem Kopf)
FP_B = 70.0
FP_N = 3.5
PLATE_TAB_W = 24.0       # Lasche oben in das Deckbrett
PLATE_TAB_Z = 200.0      # Oberkante Lasche
PLATE_SCREW_Z = 195.5

# --- Beine (gespreizt) ---
LEG_X = [16.0, 144.0]
LEG_Y = 30.0
LEG_SPLAY_Y = 9.0        # Grad nach außen
LEG_SPLAY_X = 5.0        # Grad nach vorne/hinten
LEG_R = 21.0
LEG_DOME_R = 22.0        # runde "Hüfte" oben, geht seitlich am Boden hoch
HOOF_H = 18.0            # Trennebene Bein/Huf (waagrecht)
LEG_SCREW_DX = (12.0, -14.0)   # Schraubenlage relativ zur Beinmitte (zwischen den Ringen)

# --- Kopf ---
HEAD_BACK_X = X_FRONT + PLATE_T   # 168, Rückseite Kopf
RAIL_Y = 45.0                     # Schwalbenschwanz-Schienen auf der Frontplatte (je Seite 2 Stück,
RAIL_SEGS = [(62.0, 82.0, 9.0, 8.0),   # unter und über der Einlegeöffnung); z0, z1, Breite unten, oben
             (162.0, 181.0, 7.6, 6.6)]  # konisch -> verkeilt in Endlage; unten breiter als oben
RAIL_Z0, RAIL_Z1 = RAIL_SEGS[0][0], RAIL_SEGS[-1][1]

# --- Farben (Filament) ---
COLORS = {   # Farbschema: Hufe schwarz, Hörner und Maul beige, Augen weiß, Pupillen schwarz, alles andere braun
    "braun":   ("Braun", "#C4823F"),
    "beige":   ("Beige", "#EBCFA6"),
    "schwarz": ("Schwarz", "#141414"),
    "weiss":   ("Weiß", "#F2F2EE"),
}
