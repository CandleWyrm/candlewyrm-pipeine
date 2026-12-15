#!/usr/bin/env bash
# Sparse-checkout only the VSCO 2 CE instruments the scores use (~650 MB).
set -e
DEST=${VSCO:-vsco}
[ -d "$DEST/.git" ] || git clone -q --depth 1 --filter=blob:none --no-checkout https://github.com/sgossner/VSCO-2-CE.git "$DEST"
cd "$DEST"
git sparse-checkout init --no-cone
git sparse-checkout set "/Strings/Cello Section/susvib/" "/Strings/Viola Section/susvib/" "/Strings/Violin Section/susVib/" \
  "/Strings/Solo Contrabass/SusNV/" "/Brass/F Horn/sus/" "/Strings/Violin Section/Trem/" "/Strings/Cello Section/trem/" \
  "/Strings/Harp/" "/Percussion/BDrumNewhit_*" \
  "/Keys/Upright Piano/*_dyn2_rr1_*"
git checkout -q HEAD
