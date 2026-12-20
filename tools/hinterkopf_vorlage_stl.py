#!/usr/bin/env python3
"""Hinterkopf-Vorlage (STEP des Auftraggebers) für die Blender-Bearbeitung vernetzen.
Aufruf: python3 tools/hinterkopf_vorlage_stl.py [aus.stl]   (Standard: /tmp/yarncow_build/hinterkopf_vorlage.stl)
Danach: blender -b --python-exit-code 1 -P tools/blender/hinterkopf_fell.py -- <vorlage.stl> cad/assets/blender/hinterkopf.stl"""
import os, sys
import cadquery as cq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dst = sys.argv[1] if len(sys.argv) > 1 else "/tmp/yarncow_build/hinterkopf_vorlage.stl"
s = cq.importers.importStep(os.path.join(ROOT, "cad", "assets", "hinterkopf_vorlage.step"))
cq.exporters.export(s, dst, tolerance=0.02, angularTolerance=0.1)
print("geschrieben", dst)
