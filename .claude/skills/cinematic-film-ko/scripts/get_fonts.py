#!/usr/bin/env python3
"""Fetch open-licensed fonts for any text role this machine cannot match (Linux and Windows lack the
Mac faces the looks were designed with), into <project>/fonts/<role>.ttf where the engine finds them.

  python3 get_fonts.py --project my-film            # only roles that would fall back to the system default
  python3 get_fonts.py --project my-film --force    # replace them all

  python3 get_fonts.py --project my-film --korean   # Hangul faces for every role (automatic when script.json is Korean)

  cond -> Bebas Neue (SIL Open Font License): condensed caps for labels, numbers, stamps, captions
  hand -> Homemade Apple (Apache 2.0): handwriting for ledger entries

  Korean: Black Han Sans (cond), Nanum Gothic (label, labelm), Nanum Myeongjo (serif),
  Nanum Gothic Coding (mono), Nanum Pen Script (hand), all SIL Open Font License

All come from the Google Fonts repository on GitHub. Keep the licence notes with the project if
you share it.
"""
import argparse
import pathlib
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
UA = "cinematic-film/1.0 (+https://github.com/Moh4696/cinematic-skill)"
FONTS = {
    "cond": ("https://raw.githubusercontent.com/google/fonts/main/ofl/bebasneue/BebasNeue-Regular.ttf", "Bebas Neue", "SIL Open Font License 1.1"),
    "hand": ("https://raw.githubusercontent.com/google/fonts/main/apache/homemadeapple/HomemadeApple-Regular.ttf", "Homemade Apple", "Apache License 2.0"),
}

GF = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
OFL = "SIL Open Font License 1.1"
KOREAN = {
    "cond": (GF + "blackhansans/BlackHanSans-Regular.ttf", "Black Han Sans", OFL),
    "label": (GF + "nanumgothic/NanumGothic-ExtraBold.ttf", "Nanum Gothic ExtraBold", OFL),
    "labelm": (GF + "nanumgothic/NanumGothic-Bold.ttf", "Nanum Gothic Bold", OFL),
    "serif": (GF + "nanummyeongjo/NanumMyeongjo-Bold.ttf", "Nanum Myeongjo Bold", OFL),
    "mono": (GF + "nanumgothiccoding/NanumGothicCoding-Bold.ttf", "Nanum Gothic Coding Bold", OFL),
    "hand": (GF + "nanumpenscript/NanumPenScript-Regular.ttf", "Nanum Pen Script", OFL),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--korean", action="store_true", help="Hangul faces for every role")
    a = ap.parse_args()
    from engine import resolve_typeface
    from speech import has_hangul
    sp = pathlib.Path(a.project) / "script.json"
    korean = a.korean or (sp.exists() and has_hangul(sp.read_text(encoding="utf-8")))
    fdir = pathlib.Path(a.project) / "fonts"; fdir.mkdir(parents=True, exist_ok=True)
    notes = []
    for role, (url, name, lic) in (KOREAN if korean else FONTS).items():
        _, desc = resolve_typeface(role, fdir)
        # a Latin system face draws Hangul as empty boxes, so Korean films only accept a project file
        if not a.force and (desc.endswith("(project file)") if korean else not desc.startswith("system default")):
            print(f"{role:<5} already {desc}"); continue
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            (fdir / f"{role}.ttf").write_bytes(r.read())
        print(f"{role:<5} -> fonts/{role}.ttf  ({name}, {lic})")
        notes.append(f"{role}.ttf: {name}, {lic}, from {url}")
    if notes:
        with open(fdir / "LICENSES.txt", "a", encoding="utf-8") as f:
            f.write("\n".join(notes) + "\n")


if __name__ == "__main__":
    main()
