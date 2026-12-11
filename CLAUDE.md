# Pixel Merger

Pixel-2D-Merge- und Auto-Battle-Spiel in **Godot 4.7.2** (GDScript), 640x360. Ziele: Android (Debug-APK als Alpha-Release), Browser (GitHub Pages). Sprache im Code und in der Oberfläche: Deutsch, Englisch per Übersetzung. Lizenz: GPL v3.

Spielidee und Regeln: `docs/GAME_DESIGN.md`. Android-Build und Signierung: `docs/ANDROID.md`.

## Inhalte werden generiert

Einheiten, Sprites, Sounds und Namen kommen aus Python-Skripten (nur Standardbibliothek). **Nie die erzeugten Dateien von Hand ändern**, sondern die Quelle und neu erzeugen.

| Quelle | Erzeugt |
|---|---|
| `tools/content.py` | Linien, Kombinationen, Fähigkeiten, Eigenart (`LINE_PROFILE`, `COMBO_SIGNATURE`, die inhaltliche Wahrheit) |
| `tools/generate_data.py` | `data/*.tres` (Einheiten, Rezepte, Gegner und Bosse aus den Tabellen `ENEMIES`/`BOSSES`), `scripts/i18n/names_en.gd` |
| `tools/generate_sprites.py` | Schreibt Sprites, Animationsstreifen (`assets/sprites/anim/`), Arena, Dorf und Oberflächenbilder (`assets/sprites/tiles/`) |
| `tools/sprite_dcss.py` | Zuordnung Einheit/Gegner zu Dungeon-Crawl-Kachel oder Puppenfigur, eigenes Pferd und Ei, 16 Animationsbilder je nach Körperbau (`BODY_FRAMES`; Drehen nur um 90° exakt oder 45° per RotSprite, Sterben wird dunkler statt durchsichtig). Waffen der Puppenfiguren (`weapon_of`, `WEAPONS`): Waffenkachel magenta eingefärbt, auf die SD-Figur übertragen; im Angriff schwingt, sticht, spannt oder hebt sie sich (`WIELD`) |
| `tools/arena_dcss.py` | Arenen (Kreuz in fünf Stilen, Bossarenen) und ihre Grundrisse `LAYOUTS`; schreibt `scripts/arena_layouts.gd`. Nimmt die SD-Texturen (`SD_TEXTURES`) und gemalten Bossarenen aus `tools/sd/`, wenn vorhanden |
| `tools/tiles_dcss.py` | Dorf, Hindernisse, Knöpfe und Leisten aus Kacheln (Maße passend zu `village.gd`), holt die Arenen aus `arena_dcss.py` |
| `tools/sd/` | Mit Stable Diffusion erzeugte Arena-Texturen (`textures/`), Bossarenen (`arenas/`), Dorf (`village.png`), Boss-Sprites (`sprites/`, Pixel-Art-LoRA und freigestellt; `sprite_dcss.sd_sprite`) und die übrigen Figuren (`sprites/units/`, `sprites/enemies/`, die Kachelfigur als img2img-Vorlage, Kombinationen ein Bild für alle Stufen; `sprite_dcss.sd_figure`, Auswahl in `FIGURES`). Neu erzeugt sie `tools/import_sd.py textures\|bosses\|village\|sprites\|figures` (einmalig, braucht Pillow und ComfyUI, Adresse in `COMFYUI`). Nicht exakt reproduzierbar: mit `--seeds` Varianten erzeugen (`tools/sd/candidates/`, nicht im Repo), ansehen, Seed in die Tabelle eintragen. Grundriss einer Bossarena geändert: Bossarenen neu erzeugen |
| `tools/palette.py` | Spielpalette (`PALETTE`, 64 Farben): `snap` (Generator, binäre Transparenz mit Bayer-Raster), `downscale_mode` (SD-Import), Nachschlagetabelle `assets/sprites/palette_lut.png` für den Kerker-Shader. Neu ableiten: `palette.py derive <screenshots>` |
| `tools/pixel_image.py` | PNG lesen und schreiben, Bilder zusammensetzen, `scale2x` (für RotSprite), `rim_light` (heller Rand oben links, im Generator auf jede Figur) (nur Standardbibliothek) |
| `tools/dcss/` | Verwendete Kacheln aus Dungeon Crawl Stone Soup (CC0). Neue Kacheln holt `tools/import_dcss.py <Paketordner>` (einmalig, braucht Pillow) |
| `tools/sprite_kits.py`, `tools/sprite_clonk.py`, `tools/sprite_styles.py` | Früherer Clonk-Stil (`generate_sprites.py --figures clonk`, `--classic`); nutzt noch `generate_icon.py` |
| `tools/generate_logo.py` | Titel-Logo `assets/logo/logo_doom.png` |
| `tools/generate_icon.py` | App-Icons (mit denselben Grundfiguren) |
| `tools/generate_audio.py` | Sound-Effekte und Musik: CC0-Aufnahmen laut `CC0_SFX`, der Rest und die Musik synthetisch |
| `tools/sfx_cc0/` | Verwendete CC0-Effekte (Kenney, Juhani Junkala) als WAV. Neue holt `tools/import_sfx.py <Paketordner>` (einmalig, braucht ffmpeg) |
| `tools/i18n_names.py` | Deutsch-Englisch-Wörterbuch aller Namen (jeder Name muss drinstehen, sonst bricht der Generator ab) |

Nach Änderungen: `python3 tools/generate_data.py` und/oder `python3 tools/generate_sprites.py`, dann `godot --headless --path . --import`.

## Aufbau

- Autoloads (Reihenfolge): `Game`, `Registry`, `Loc`, `Sound`, `Achievements`, `Progress` (`scripts/autoload/`).
- Hauptszene ist das Menü (`scenes/menu.tscn`), das Spiel `scenes/main.tscn` (`scripts/main.gd`, y-sortiert).
- Kampf: `scripts/combatant.gd`. Fähigkeiten: `scripts/abilities.gd` (Daten) plus `scripts/ability_casts.gd` (Wirkung, `AbilityCasts.cast`).
- Eigenart der Einheiten: `scripts/behaviors.gd` (Verhalten), `scripts/attack_kinds.gd` (Angriffsformen), `scripts/traits.gd` (Merkmale und Signaturen aus Bausteinen, `Traits.KEYS`). `tools/generate_data.py` bricht ab, wenn zwei Linien gleich sind, eine Signatur doppelt ist oder eine Id im Skript fehlt.
- Gegner (`data/enemies/`, Tabellen `ENEMIES` und `BOSSES` in `tools/generate_data.py`, nie die .tres von Hand ändern): nutzen dieselben Bausteine wie Einheiten (`ability`, `behavior`, `fx` aus `Traits.KEYS`), bei ihnen wirken Verteidigung, Auren und Tod, nicht die Zusatzwirkung von Treffern (`Combatant.land_hit`). Ab Runde 8 manche als Elite (`Combatant.make_elite`). Neuer Gegner: Eintrag in `ENEMIES`, Kachel in `ENEMIES` und Körperbau in `ENEMY_BODY` (`tools/sprite_dcss.py`), englischer Name in `tools/i18n_names.py`, dann beide Generatoren.
- Spielstand: `scripts/run_save.gd` speichert den laufenden Lauf (`user://run.cfg`), `Progress` Geheimrezepte und Rekord.
- Steuerung: `scripts/player_input.gd` (Tastenkürzel, Maus oder Touch, Hilfe im Menü), Eingabe in `main.gd` (Maus: links wählen, rechts befehlen; Touch: Tippen, langes Drücken), Knopf-Kürzel und Esc in `hud.gd`.
- Oberfläche: `scripts/hud.gd`, `recipe_book.gd`, `shop.gd`, `village.gd`, `unit_card.gd`, `game_over_panel.gd`, `pause_panel.gd` (Menü mit Steuerung), `tutorial.gd`, `ui_theme.gd` (im Code gezeichnet, Farben aus `art_style.gd`).
- Bildstil: `scripts/art_style.gd` (Oberflächenfarben und -bilder, Logo, Auswahl) plus `shaders/art_style.gdshader` (Nachbearbeitung über das ganze Bild, von `Game` eingehängt). Standard ist `ArtStyle.DEFAULT` (`dungeon`), er muss zu den erzeugten Sprites passen; er zieht das ganze Bild auf die Palette, neue Farben im Code also aus `tools/palette.py` wählen.
- Spielfeld: `scripts/world.gd` (Grundriss der Runde, Hindernisse, Kollision). Normale Runden: Kreuz, Bossrunden: eigene Arena. Begehbare Rechtecke und Tore stehen im erzeugten `scripts/arena_layouts.gd`, Boden und Mauern sind die Bilder `assets/sprites/tiles/arena*.png` (`arena.png` ist auch der Menü-Hintergrund).
- Animation: `Combatant` zeichnet aus dem Streifen `assets/sprites/anim/<ordner>/<id>.png` (4 Bilder Stehen, 4 Laufen, 4 Angriff, 4 Tod; `DeathAnim` spielt den Tod ab); `Combatant.frames_texture` liefert Stehen/Laufen für Oberflächen.
- Texte: deutsche Strings stehen im Code in `tr()` (statisch: `TranslationServer.translate`). Die englische Übersetzung steht in `scripts/i18n/ui_en.gd`. **Jeder neue deutsche Text braucht dort einen Eintrag**, der Schlüssel muss exakt dem deutschen Text entsprechen.

## Fallstricke

- **Pixelschrift** monogram (`assets/fonts/pixel_font.tres`, CC0, als Projektschrift ohne Kantenglättung): nur in Größe 16, 32 oder 48 scharf, andere Größen erzeugen ungleich große Pixel. Zeilenhöhe 13 px, Zeichen 6 px breit (alle gleich), längere Texte also früh auf Platz prüfen (Screenshots auf Deutsch, `SHOT_LANG=de`). Nur Zeichen aus Latein-1 plus Gedankenstrich und Mittelpunkt, keine Symbole wie ★, ✕, ▼, Pfeile oder Emoji (die Schrift hat sie nicht, im Browser gibt es keine Ersatzschrift).
- **Web-Export ohne Threads** (läuft auf GitHub Pages). Beenden-Knopf ist im Browser ausgeblendet, Vollbild nur außerhalb von Android.
- **Headless-Läufe** bleiben Deutsch und speichern weder Erfolge noch Fortschritt noch den Lauf (`RunSave.enabled`).
- Dev-Tests setzen oft Positionen und Gold selbst. Startfiguren und Gegner sind zufällig verteilt: Tests dürfen nicht von Zufall abhängen (die CI war deshalb schon zweimal rot).
- Beim Löschen von Einheiten `discard()` verwenden, ein freigegebenes Objekt gilt in Godot 4 nicht als `null`: `is_instance_valid` prüfen.
- Versionsnummer: `project.godot` (`config/version`) und `export_presets.cfg` (`version/name`, `version/code`) müssen übereinstimmen, der Events-Test prüft das.

## Tests (alle ohne Fenster)

```bash
godot --headless res://scenes/dev/smoke.tscn        # Runden durchspielen, Spiellogik
godot --headless res://scenes/dev/input_test.tscn   # Eingabe: Maus, Touch, Tasten, Ziehen, Merge, Befehle
godot --headless res://scenes/dev/anim_test.tscn    # Angriffe, alle Fähigkeiten (dauert 2-3 Minuten)
godot --headless res://scenes/dev/units_test.tscn   # Eigenart: Verhalten, Angriffsformen, Merkmale, Streifen
godot --headless res://scenes/dev/events_test.tscn  # Boss-/Bonusrunden, Erfolge, Gelände, Version
godot --headless res://scenes/dev/fuzz_test.tscn    # Zufallseingaben (Maus, Touch, Tasten) über viele Runden, sucht Abstürze
```

Ausgabe prüfen auf `... OK` (auch `SMOKE-TEST OK`), keine Zeilen mit `FAIL`, `SCRIPT ERROR` oder `ERROR`. Die CI (`.github/workflows/android.yml`) führt alle sechs aus. Screenshots: `scenes/dev/shot.tscn` (braucht ein Fenster oder Xvfb), z.B. `SHOT_ROUND=15 godot res://scenes/dev/shot.tscn -- <Ordner> arena` für die Arena einer Runde.

## Release

1. Version in `project.godot` und `export_presets.cfg` erhöhen (Code +1), `docs/ANDROID.md` anpassen.
2. Events-Test laufen lassen, APK bauen (der Debug-Schlüssel muss derselbe bleiben, sonst lässt sich die App nicht aktualisieren; das Skript prüft ihn, siehe `docs/ANDROID.md`): `ANDROID_HOME=~/.local/opt/android-sdk JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 tools/build_android.sh`, mit `aapt2 dump badging` die Version prüfen.
3. Committen, pushen, Tag **`alpha-X.Y.Z`** setzen und als Prerelease mit der Debug-APK anlegen (`gh release create`).
4. **Kein `v*`-Tag verwenden**: Der löst in der CI den signierten Release-Job aus, der Geheimnisse braucht.
5. Die Web-Version baut `.github/workflows/pages.yml` bei jedem Push auf `main` selbst: https://aikitori.github.io/pixel-merger/

## Konventionen

- Commits von `aikitori <88290076+aikitori@users.noreply.github.com>`, Nachrichten auf Deutsch, Zusammenfassung in einer Zeile.
- Nie Keystores, Passwörter oder Geheimnisse einchecken (`.gitignore` schließt `build/`, `*.keystore`, `*.jks` aus).
- Keine Modellnamen in Code, Dokumenten oder Release-Texten.
- Code-Kommentare auf Deutsch, knapp, nur wo das Warum nicht offensichtlich ist.
- Neue Funktionen in `docs/GAME_DESIGN.md` festhalten.
