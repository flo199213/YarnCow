"""Zentrale Maße und Toleranzen (mm). Koordinaten der Baugruppe:
X = nach vorne (Kopf), Y = linke Seite der Kuh, Z = oben, Boden z = 0."""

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

# --- Wolle / Käfig ---
YARN_D = 110.0
YARN_L = 160.0
ZC = 113.0               # Höhe der Käfigachse über Boden
R_I = 56.5               # Rippen innen
R_O = 62.0               # Rippen außen
R_C = 57.0               # Wiege in Boden/Deckbrett
X_REAR = 0.0             # Innenfläche Rückplatte
X_FRONT = 160.0          # Innenfläche Frontplatte
PLATE_T = 8.0
RING_W = 16.0
RING_X = [27.2, 62.4, 97.6, 132.8]
RING_CH = 1.2            # Fasen an den Rippen

# --- Boden ---
BASE_HW = 45.0           # halbe Breite
BASE_Z0 = ZC - 68.0      # Unterkante = 45
BASE_ZS = ZC - 56.0      # Oberkante Seitenwand

# --- Deckbrett ---
PLANK_HW = 28.0
PLANK_ZT = ZC + 74.0     # Oberkante = 187
PLANK_ZS = ZC + 56.0     # Unterkante Seitenwand

# --- Frontplatte (Superellipse) ---
FP_A = 74.0
FP_B = 68.0
FP_N = 4.0
REAR_R = 65.0            # Rückplatte (Kreis)

# --- Beine ---
LEG_X = [14.0, 146.0]
LEG_Y = 26.0
LEG_TOP_D = 36.0
HOOF_H = 12.0

# --- Kopf ---
HEAD_BACK_X = X_FRONT + PLATE_T   # 168, Rückseite Kopf
HEAD_Z0 = 50.0                    # Unterkante Kopf
RAIL_Y = 64.0                     # Schwalbenschwanz-Schienen
RAIL_Z0 = 70.0
RAIL_Z1 = 156.0

# --- Farben (Filament) ---
COLORS = {
    "holz":    ("Holzbraun", "#C4823F"),
    "beige":   ("Hellbeige", "#EBCFA6"),
    "dunkel":  ("Dunkelbraun", "#4E3020"),
    "schwarz": ("Schwarz", "#141414"),
}
