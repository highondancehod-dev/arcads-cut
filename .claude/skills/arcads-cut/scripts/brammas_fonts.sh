#!/usr/bin/env bash
# Fetch Mukta Malar (SIL OFL), the Brammas brand font for Tamil, from the Google Fonts repository. Needed only for Tamil captions.
set -e
cd "$(dirname "$0")/../fonts"
BASE="https://raw.githubusercontent.com/google/fonts/main/ofl/muktamalar"
[ -s MuktaMalar-Bold.ttf ] || { curl -fsSL "$BASE/MuktaMalar-Bold.ttf" -o MuktaMalar-Bold.ttf.part && mv MuktaMalar-Bold.ttf.part MuktaMalar-Bold.ttf; }
[ -s OFL-MuktaMalar.txt ] || curl -fsSL "$BASE/OFL.txt" -o OFL-MuktaMalar.txt
echo "READY: Tamil captions now use Mukta Malar"
