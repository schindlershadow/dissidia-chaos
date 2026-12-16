#!/usr/bin/env python3
"""Builds the playable Chaos as a ready mod folder and its release zip, from YOUR OWN Dissidia 012 game.
For the maintainer only: players install the zip in the game (Settings > Mods > Install Mod (.zip)) and run nothing.

    package.py [--game DIR] [--tools DIR] [--art DIR] [--into MODS] [--version V]

  --game DIR   the game's install folder, the one with disc0/ (default ~/Games/Dissidia012), or a recomp work folder
  --tools DIR  the game's tools (default: DIR/tools, else $DISSIDIA_REPO/tools); needs release v0.1.34 or newer
  --art DIR    optional menu pictures: chaos_head.png, chaos_full.png, chaos_logo.png (without them: Feral Chaos's)
  --into MODS  also put the folder into this mods folder (to test it: the game's mods/, or ./mods for run.sh)
  --version V  default: the VERSION file

Writes dist/chaos/ (mod.json + install/) and dist/DissidiaChaos-<version>.zip (+ .sha256). The folder is the recomp's
installed-mod format: a slot-less roster line (the game gives Chaos his charId at start), his menu pictures and name in
install/menu_add/, his abilities as install/abilities.add (merged with other mods' at start), the rest as game files.
Nothing in it is a script, so Install Mod accepts it, and Settings > Mods turns it on and off.

The zip holds files built from the game disc (the boss' model, costume data, voice bank and move set, changed).
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE, SLOT, FOLDER = "chs100", 35, "chaos"     # SLOT: only the scratch build's; the game assigns the real charId
PAD = 2600000              # bytes: above the retail model staging block (2,506,752) so the game raises its budget to this
DESCRIPTION = ("Normal Chaos, the final boss, as a playable character: 8 brave and 5 HP attacks, his own model and voice.\n"
               "Both players of a multiplayer match need it on.")
PAGE = "https://github.com/schindlershadow/dissidia-chaos"


def die(msg):
    sys.exit("package.py: " + msg)


def find_tools(game, given):
    cands = [given] if given else [os.path.join(game, "tools"), os.path.join(game, "game", "tools")]
    if not given and os.environ.get("DISSIDIA_REPO"):
        cands.append(os.path.join(os.environ["DISSIDIA_REPO"], "tools"))
    for d in cands:
        if d and os.path.isfile(os.path.join(d, "charmod.py")) and os.path.isfile(os.path.join(d, "ability_add.py")):
            return os.path.abspath(d)
    die("no game tools with charmod.py and ability_add.py in %s (release v0.1.34 or newer; or --tools DIR)" % ", ".join(c for c in cands if c))


def run(args, **kw):
    r = subprocess.run([sys.executable] + args, **kw)
    if r.returncode:
        die("%s failed (exit %d)" % (" ".join(os.path.basename(a) for a in args[:2]), r.returncode))


def build(tools, game, mods, art, tmp):
    """Chaos into the (empty) scratch mods dir `mods`, as a build of slot SLOT: what charmod.py package turns into a folder."""
    disc = os.path.join(game, "disc0")
    get_py = os.path.join(tools, "package_extract.py")

    def get(path, dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        run([get_py, disc, "get", path, dst], stdout=subprocess.DEVNULL)

    print("reading the boss' files from the disc ...")
    get("obj/p_org200_s_hard.gmo", os.path.join(tmp, "body.gmo"))
    get("obj/p_org200_s_hard.cosx", os.path.join(tmp, "body.cosx"))
    get("obj/p_org200_02.objx", os.path.join(tmp, "boss.objx"))
    get("menu/jp/battle/chara_image/p_org200_normal.gim", os.path.join(tmp, "hud.gim"))
    run([os.path.join(HERE, "tools", "make_objx.py"), tools, os.path.join(tmp, "boss.objx"), os.path.join(tmp, "p_chaos.objx")])
    run([os.path.join(HERE, "tools", "make_hud.py"), tools, os.path.join(tmp, "hud.gim"), os.path.join(tmp, "hud.png")])

    # the kit's names and help texts: new_character.py / roster_mainbin.py read them from the mods dir
    shutil.copy(os.path.join(HERE, "extra_abilities.json"), os.path.join(mods, "extra_abilities.json"))
    args = [os.path.join(tools, "new_character.py"), "--work", game, "--mods", mods, "--slot", str(SLOT), "--code", CODE,
            "--like", "org210", "--name", "Chaos", "--series", "FINAL FANTASY",
            "--model", os.path.join(tmp, "body.gmo"), "--objx", os.path.join(tmp, "p_chaos.objx")]
    for flag, name in (("--portrait", "chaos_head.png"), ("--slidein", "chaos_full.png"), ("--logo", "chaos_logo.png")):
        if art and os.path.isfile(os.path.join(art, name)):
            args += [flag, os.path.join(art, name)]
    print("building the character ...")
    run(args, stdout=subprocess.DEVNULL)

    # The game raises its model memory budget only when a model file in obj/ (a mod folder's too) is bigger than a retail
    # one, and an extra character's menu pack needs that raise (without it the battle never finishes loading). The manikin
    # body is never used by a player, so it carries the padding (trailing zeros are ignored by the model loader).
    zako = os.path.join(mods, "obj", "p_%s_zako.gmo" % CODE)
    if os.path.getsize(zako) < PAD:
        with open(zako, "ab") as f:
            f.write(bytes(PAD - os.path.getsize(zako)))
    # the boss' own costume data (it names the voice-bank suffix), voice bank, face strip, banner and talk portraits
    for v in ("1p", "2p", "zako"):
        shutil.copy(os.path.join(tmp, "body.cosx"), os.path.join(mods, "obj", "p_%s_%s.cosx" % (CODE, v)))
    battle = os.path.join(mods, "voice", "en", "battle")
    os.makedirs(battle, exist_ok=True)
    for f in os.listdir(battle):
        if f.startswith("voice_p_%s_" % CODE):
            os.remove(os.path.join(battle, f))
    get("voice/en/battle/voice_p_org200_s_hard.scd", os.path.join(battle, "voice_p_%s_s_hard.scd" % CODE))
    with open(os.path.join(mods, "voice", "en", "voice_load_p_%s.bin" % CODE), "wb") as f:   # empty cue table
        f.write(b"VOLD\x14\x08\x10\x20" + bytes(8))
    import gim_encode as ge
    from PIL import Image
    img = Image.open(os.path.join(tmp, "hud.png"))
    base = os.path.join(mods, "menu", "jp", "battle", "chara_image", "p_%s_" % CODE)
    tmpl = open(base + "1p.gim", "rb").read()
    for v in ("1p", "2p", "zako"):
        open(base + v + ".gim", "wb").write(ge.encode(tmpl, img))
    for path, dst in (("menu/jp/common/chara_face_in_name/p_org200_face_in_name.gim", "menu/jp/common/chara_face_in_name/p_%s_face_in_name.gim"),
                      ("menu/en/battle/encount/encount_text_tim2/encount_org200.gim", "menu/en/battle/encount/encount_text_tim2/encount_%s.gim"),
                      ("menu/jp/talkevent/tim2/chara/b_talk_org200.gim", "menu/jp/talkevent/tim2/chara/b_talk_%s.gim"),
                      ("menu/jp/talkevent/tim2/chara/t_talk_org200.gim", "menu/jp/talkevent/tim2/chara/t_talk_%s.gim")):
        get(path, os.path.join(mods, *(dst % CODE).split("/")))
    shared_menu_pictures(disc, mods)


def shared_menu_pictures(disc, mods):
    """The Customization, Story and world map pictures (what charmod.py build puts in those packs; new_character.py does not),
    so that charmod.py package finds them and puts them in install/menu_add/ with the Quick Battle ones."""
    import charmod_avatars as AV
    import package_extract as PE
    line = next(l.split() for l in open(os.path.join(mods, "roster.txt")) if l.split()[1:2] == [CODE])
    kv = {k: int(v) for k, v in (t.split("=", 1) for t in line[3:] if "=" in t) if k in ("tile", "name", "logo") and v.isdigit()}
    m = {"character": {"code": CODE, "based_on_id": int(line[2])}, "menu_ids": kv}
    files = {}
    for dp, _, fns in os.walk(os.path.join(mods, "menu")):
        for f in fns:
            if f.endswith(".gim"):
                files[os.path.relpath(os.path.join(dp, f), mods).replace(os.sep, "/")] = open(os.path.join(dp, f), "rb").read()
    pkg = PE.Package(disc)
    g3p = os.path.join(mods, AV.G3_PATH)
    g3b = open(g3p, "rb").read() if os.path.exists(g3p) else None
    cust = AV.customize_pictures(m, files, g3b, pkg)
    packs = ((AV.CUST_PATH, AV.write_customize_pack(mods, pkg, {SLOT: cust}, [SLOT])),
             (AV.STORY_PATH, AV.write_story_pack(mods, pkg, {SLOT: AV.story_pictures(m, files, cust, g3b)}, [SLOT])),
             (AV.WORLDMAP_PATH, AV.write_worldmap_pack(mods, pkg, {SLOT: AV.worldmap_face(m, files, cust[2], pkg)}, [SLOT])))
    for rel, data in packs:
        if data is not None:
            os.makedirs(os.path.dirname(os.path.join(mods, rel)), exist_ok=True)
            open(os.path.join(mods, rel), "wb").write(data)


def package(tools, game, art, out_dir, version):
    """-> path of out_dir/chaos: charmod.py package's own conversion (slot-less roster line, menu_add/, abilities.add, checked
    against the build byte for byte), run on the build above instead of on a character source folder."""
    import charmod as CM
    tmp = tempfile.mkdtemp(prefix="chaos_")
    try:
        def scratch_build(a, added):
            build(tools, game, a.mods, art, tmp)
            return 0
        CM._build = scratch_build
        CM.load_mod = lambda name, mods=None: {"display": "Chaos", "character": {"name": "Chaos", "code": CODE}}
        if CM.cmd_package(argparse.Namespace(names=[FOLDER], out=out_dir, disc=os.path.join(game, "disc0"))):
            die("charmod.py package failed")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    root = os.path.join(out_dir, FOLDER)
    p = os.path.join(root, "mod.json")
    mj = json.load(open(p, encoding="utf-8"))
    mj.update({"name": "Chaos", "display": "Chaos (playable)", "description": DESCRIPTION, "version": version, "page": PAGE})
    json.dump(mj, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return root


def zip_folder(root, out, version):
    """A zip with the mod folder as its one top-level folder, which Install Mod (.zip) takes as is."""
    name = os.path.basename(root)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, dns, fns in os.walk(root):
            dns.sort()
            for f in sorted(fns):
                full = os.path.join(dp, f)
                info = zipfile.ZipInfo("%s/%s" % (name, os.path.relpath(full, root).replace(os.sep, "/")), date_time=(2026, 12, 16, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16             # no execute bits: Install Mod refuses anything that looks like a program
                z.writestr(info, open(full, "rb").read())
    digest = hashlib.sha256(open(out, "rb").read()).hexdigest()
    open(out + ".sha256", "w").write("%s  %s\n" % (digest, os.path.basename(out)))
    return digest


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--game", default=os.environ.get("WORK") or os.path.expanduser("~/Games/Dissidia012"))
    ap.add_argument("--tools")
    ap.add_argument("--art", default=os.environ.get("ART") or os.path.join(HERE, "art"))
    ap.add_argument("--into")
    ap.add_argument("--version", default=open(os.path.join(HERE, "VERSION")).read().strip())
    a = ap.parse_args()
    game = os.path.abspath(os.path.expanduser(a.game))
    if not os.path.isfile(os.path.join(game, "disc0", "PSP_GAME", "USRDIR", "DATA", "PACKAGE.BIN")):
        die("%s has no disc0/PSP_GAME/USRDIR/DATA/PACKAGE.BIN (--game DIR)" % game)
    tools = find_tools(game, a.tools)
    sys.path.insert(0, tools)
    import pydeps                      # numpy / Pillow at the versions the game's tools pin (tools/.venv; Python 3.11+)
    pydeps.require()

    dist = os.path.join(HERE, "dist")
    os.makedirs(dist, exist_ok=True)
    shutil.rmtree(os.path.join(dist, FOLDER), ignore_errors=True)
    root = package(tools, game, a.art, dist, a.version)
    out = os.path.join(dist, "DissidiaChaos-%s.zip" % a.version)
    print("%s\n%s  sha256 %s" % (root, out, zip_folder(root, out, a.version)))
    if a.into:
        dst = os.path.join(os.path.abspath(a.into), FOLDER)
        old = os.path.join(dst, "mod.json")
        enabled = json.load(open(old, encoding="utf-8")).get("enabled", True) if os.path.isfile(old) else True
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(root, dst)
        if not enabled:                                     # as Install Mod does: an update keeps "enabled": false
            p = os.path.join(dst, "mod.json")
            mj = json.load(open(p, encoding="utf-8"))
            mj["enabled"] = False
            json.dump(mj, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("installed into %s" % dst)


if __name__ == "__main__":
    main()
