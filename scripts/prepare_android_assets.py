#!/usr/bin/env python3
"""Deterministically prepare bundled offline web assets for the Android APK.

Populates android/app/src/main/assets/web/ from the repository's source HTML,
vendored Leaflet 1.9.4 assets, and survey JSON/GeoJSON datasets, while:
  - Replacing CDN Leaflet tags with local bundled leaflet/leaflet.css & leaflet.js
  - Stripping the web-only GoatCounter analytics script tag
  - Deduplicating repeated NHLE/OSM features across domain GeoJSONs so the
    bundled Android dataset loads quickly offline with identical tab counts
  - Generating a pure-source OsmAnd plugin (.osf) and GPX waypoint export
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from export_osmand_plugin import export_osmand_files  # noqa: E402


def _clean_grid_id(val: Any) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(val or "").upper())


def _dedup_key(p: Dict[str, Any], mode: str) -> str:
    k = _clean_grid_id(p.get("os_grid_ref"))
    if mode == "known":
        mm = p.get("matched_monument")
        if isinstance(mm, dict) and mm.get("list_entry"):
            return f"nhle_{mm['list_entry']}"
        osm = p.get("osm_archaeology_matches")
        if isinstance(osm, list) and osm and isinstance(osm[0], dict) and osm[0].get("osm_id"):
            return f"osm_{osm[0]['osm_id']}"
    if not k:
        k = f"{p.get('os_grid_ref')}_{p.get('easting')}_{p.get('northing')}_{p.get('predicted_class', '')}"
    return k


def _deduplicate_features(features: List[Dict[str, Any]], mode: str) -> List[Dict[str, Any]]:
    by_id: Dict[str, Dict[str, Any]] = {}
    for f in features:
        p = (f or {}).get("properties") or {}
        dk = _dedup_key(p, mode)
        prev = by_id.get(dk)
        if prev is None:
            by_id[dk] = f
        else:
            prev_p = prev.get("properties") or {}
            prev_png = 1 if prev_p.get("diagnostic_png") else 0
            cur_png = 1 if p.get("diagnostic_png") else 0
            if cur_png > prev_png or (
                cur_png == prev_png
                and float(p.get("confidence") or 0.0) > float(prev_p.get("confidence") or 0.0)
            ):
                by_id[dk] = f
    return list(by_id.values())


def _compact_feature(f: Dict[str, Any]) -> Dict[str, Any]:
    p = dict((f or {}).get("properties") or {})
    if isinstance(p.get("nearby_nhle_monuments"), list):
        p["nearby_nhle_monuments"] = p["nearby_nhle_monuments"][:3]
    if isinstance(p.get("megalithic_portal_matches"), list):
        p["megalithic_portal_matches"] = p["megalithic_portal_matches"][:3]
    if isinstance(p.get("osm_archaeology_matches"), list):
        p["osm_archaeology_matches"] = p["osm_archaeology_matches"][:1]
    if isinstance(p.get("osm_confounder_matches"), list):
        p["osm_confounder_matches"] = p["osm_confounder_matches"][:1]
    if isinstance(p.get("environmental_confounder_hints"), list):
        p["environmental_confounder_hints"] = p["environmental_confounder_hints"][:2]
    return {
        "type": "Feature",
        "geometry": f.get("geometry"),
        "properties": p,
    }


def _compact_summary(summary: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(summary)
    if isinstance(out.get("scanned_squares"), list):
        keep_sq_keys = (
            "square_id",
            "sampling_stream",
            "os_grid_ref",
            "bounds_latlon",
            "center_lat",
            "center_lon",
            "area_km2",
            "rediscovered_nhle_scheduled_count",
            "flagged_modern_or_karst_confounders_count",
            "unidentified_candidates_count",
            "unidentified_candidates_fpr_0_01_count",
        )
        out["scanned_squares"] = [
            {k: sq[k] for k in keep_sq_keys if k in sq}
            for sq in out["scanned_squares"]
            if isinstance(sq, dict)
        ]
    return out


def _write_compact_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )


def build_atlas_home():
    return '<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<meta name="theme-color" content="#17252b">\n<title>Monolith International — Choisir un atlas</title>\n<style>\n:root{color-scheme:dark;--bg:#101a20;--panel:#1b2b32;--line:#36515c;--text:#edf4f4;--muted:#b5c6c9;--gold:#d5aa70;--blue:#7cc6e5}\n*{box-sizing:border-box}html,body{margin:0;min-height:100%;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:radial-gradient(ellipse at 50% -10%,#2d4851 0,#101a20 65%);color:var(--text)}\nbody{min-height:100dvh;display:flex;flex-direction:column}\nheader{text-align:center;padding:34px 18px 18px}.brand{font-size:12px;letter-spacing:.25em;font-weight:850;color:var(--gold)}h1{font:500 clamp(32px,7vw,52px) Georgia,serif;margin:12px 0 8px}.subtitle{color:var(--muted);max-width:680px;margin:auto;line-height:1.55}\nmain{width:min(700px,calc(100% - 28px));margin:auto;padding:20px 0 32px;flex:1}\n.panel{background:linear-gradient(150deg,rgba(255,255,255,.045),transparent 65%),var(--panel);border:1px solid var(--line);border-radius:18px;padding:20px;box-shadow:0 15px 42px #0003}\nlabel{display:block;color:var(--muted);font-size:12px;font-weight:700;margin:13px 0 7px}\nselect{width:100%;min-height:52px;padding:12px 14px;border:1px solid #47606a;border-radius:10px;background:#101e25;color:var(--text);font:inherit;font-size:16px}\n.note{color:var(--muted);font-size:12px;line-height:1.55;margin:14px 0}\n.profile{border:1px solid #3a5960;background:#12242b;border-radius:12px;padding:13px;margin-top:14px}\n.profile strong{display:block;color:var(--gold);margin-bottom:5px}.profile p{font-size:12px;color:var(--muted);line-height:1.5;margin:0}\n.remember{display:flex;align-items:center;gap:9px;color:var(--muted);font-size:12px;margin:17px 0}\n.remember input{width:18px;height:18px;accent-color:#d5aa70}\nbutton,.community{display:flex;width:100%;align-items:center;justify-content:center;min-height:50px;border:1px solid var(--gold);border-radius:10px;background:var(--gold);color:#172128;font:700 15px system-ui;text-decoration:none;cursor:pointer}\n.community{margin-top:11px;border-color:#44626c;background:#233942;color:var(--blue)}\n#status{min-height:20px;color:var(--muted);font-size:12px;margin-top:12px}\nfooter{text-align:center;color:#82969c;padding:0 16px 22px;font-size:11px}\nbutton:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid var(--blue);outline-offset:3px}\n@media(max-width:540px){header{padding-top:25px}.panel{padding:16px}main{padding-top:12px}}\n</style>\n</head>\n<body>\n<header><div class="brand">MONOLITH · INTERNATIONAL</div><h1 id="pageTitle">Choisir un atlas</h1><p class="subtitle" id="pageSubtitle">Sélectionne un pays et une langue disponibles. Le sélecteur ouvre directement l’un des atlas cartographiques pris en charge.</p></header>\n<main><section class="panel" aria-labelledby="pageTitle">\n<label for="countrySelect" id="countryLabel">Pays / territoire</label>\n<select id="countrySelect" disabled><option>Chargement…</option></select>\n<label for="languageSelect" id="languageLabel">Langue de l’interface</label>\n<select id="languageSelect" disabled><option>Chargement…</option></select>\n<p class="note" id="languageNote">Seules les langues déclarées disponibles pour le pays sélectionné sont proposées.</p>\n<div class="profile" id="profileInfo"><strong>Chargement des profils territoriaux…</strong><p id="profileText"></p></div>\n<label class="remember"><input id="rememberPreference" type="checkbox" checked><span id="rememberLabel">Mémoriser mon choix sur cet appareil</span></label>\n<button type="button" id="openAtlas" disabled>Ouvrir l’atlas</button>\n<a class="community" href="/assets/web/community-countries.html" id="communityLink">Contribuer à un nouveau pays ↗</a>\n<div id="status" role="status" aria-live="polite"></div>\n</section></main>\n<footer>Monolith International · exploration cartographique du patrimoine</footer>\n<script>\n(()=>{\n\'use strict\';\nconst BASE=\'/assets/web/france/config/\';\nconst PREF=\'monolith.preferences.v1\';\nconst $=id=>document.getElementById(id);\nlet catalog=null,profiles=new Map(),languages=new Map(),selectedProfile=null,selectedLanguage=null;\nconst fetchJson=async path=>{const r=await fetch(path,{cache:\'no-store\'});if(!r.ok)throw Error(path+\' — HTTP \'+r.status);return r.json()};\nconst message=(key,fallback)=>languages.get(selectedLanguage)?.messages?.[key]||fallback;\nfunction applyLanguage(locale){\n selectedLanguage=locale;\n const m=languages.get(locale)?.messages||{};\n document.documentElement.lang=locale;\n $(\'countryLabel\').textContent=m.selectCountry||\'Pays / territoire\';\n $(\'languageLabel\').textContent=m.selectLanguage||\'Langue de l’interface\';\n $(\'languageNote\').textContent=m.countryLanguageNote||\'Seules les langues prises en charge sont proposées.\';\n $(\'rememberLabel\').textContent=m.remember||\'Mémoriser mon choix\';\n $(\'openAtlas\').textContent=m.open||\'Ouvrir l’atlas\';\n $(\'communityLink\').textContent=(m.community||\'Contribuer à un nouveau pays\')+\' ↗\';\n $(\'communityLink\').href=\'/assets/web/community-countries.html?lang=\'+encodeURIComponent(locale);\n $(\'pageTitle\').textContent=\'Choisir un atlas\';\n}\nfunction profileName(profile,locale){\n return profile?.name?.[locale]||profile?.name?.[profile?.defaultLocale]||profile?.countryCode||\'Unknown\';\n}\nfunction fillCountries(){\n $(\'countrySelect\').innerHTML=\'\';\n for(const entry of catalog.countries.filter(c=>c.status===\'active\')){\n  const option=document.createElement(\'option\');option.value=entry.code;option.textContent=entry.name?.[\'fr-FR\']||entry.name?.[\'en-GB\']||entry.code;$(\'countrySelect\').append(option);\n }\n}\nasync function loadProfile(code,preferredLocale){\n const entry=catalog.countries.find(c=>c.code===code&&c.status===\'active\');\n if(!entry)throw Error(\'Unsupported country profile: \'+code);\n const profile=profiles.get(code)||await fetchJson(BASE+\'countries/\'+entry.profile);\n if(profile.status!==\'active\'||profile.countryCode!==code)throw Error(\'Country profile failed validation: \'+code);\n if(!Array.isArray(profile.supportedLocales)||!profile.supportedLocales.length)throw Error(\'No supported UI language for \'+code);\n const locales=profile.supportedLocales;\n for(const locale of locales)if(!languages.has(locale))languages.set(locale,await fetchJson(BASE+\'languages/\'+locale+\'.json\'));\n profiles.set(code,profile);selectedProfile=profile;\n $(\'languageSelect\').innerHTML=\'\';\n for(const locale of locales){\n  const entryLanguage=languages.get(locale);\n  const option=document.createElement(\'option\');option.value=locale;option.textContent=entryLanguage.nativeName||locale;$(\'languageSelect\').append(option);\n }\n selectedLanguage=locales.includes(preferredLocale)?preferredLocale:profile.defaultLocale;\n if(!locales.includes(selectedLanguage))selectedLanguage=locales[0];\n $(\'languageSelect\').value=selectedLanguage;applyLanguage(selectedLanguage);\n $(\'profileInfo\').querySelector(\'strong\').textContent=profileName(profile,selectedLanguage)+\' · \'+(profile.capabilities?.archaeologicalSearch||\'Profil territorial\');\n $(\'profileText\').textContent=(profile.status===\'active\'?\'Profil territorial actif\':\'Profil communautaire\')+\' · \'+profile.coordinateReferenceSystem+\' · \'+profile.sources.length+\' source(s) déclarée(s)\';\n $(\'openAtlas\').disabled=false;\n}\nasync function openSelected(){\n if(!selectedProfile||!selectedLanguage)return;\n const entry=catalog.countries.find(c=>c.code===selectedProfile.countryCode);\n if(!entry||!entry.supportedLanguages.includes(selectedLanguage)||!selectedProfile.supportedLocales.includes(selectedLanguage)){\n  $(\'status\').textContent=message(\'unsupported\',\'This combination is unavailable.\');return;\n }\n const allowedAtlasRoutes={FR:\'/assets/web/france/web/index.html\',GB:\'/assets/web/index.html\'};\n const expectedTarget=allowedAtlasRoutes[selectedProfile.countryCode];\n const target=selectedProfile.atlasEntry;\n if(!entry||entry.status!==\'active\'||!expectedTarget||entry.profile!==(\'profiles/\'+selectedProfile.countryCode+\'.json\')||\n    !entry.supportedLanguages.includes(selectedLanguage)||\n    !selectedProfile.supportedLocales.includes(selectedLanguage)||\n    target!==expectedTarget||!target.startsWith(\'/assets/web/\')){\n  $(\'status\').textContent=message(\'unsupported\',\'Cette combinaison pays/langue ou cette destination n’est pas autorisée.\');return;\n }\n if($(\'rememberPreference\').checked){\n  localStorage.setItem(PREF,JSON.stringify({countryCode:selectedProfile.countryCode,locale:selectedLanguage}));\n }else localStorage.removeItem(PREF);\n window.location.assign(target);\n}\nasync function init(){\n try{\n  catalog=await fetchJson(BASE+\'countries/catalog.json\');\n  const saved=(()=>{try{return JSON.parse(localStorage.getItem(PREF)||\'null\')}catch{return null}})();\n  fillCountries();$(\'countrySelect\').disabled=false;\n  const codes=catalog.countries.filter(c=>c.status===\'active\').map(c=>c.code);\n  const code=codes.includes(saved?.countryCode)?saved.countryCode:(codes.includes(catalog.defaultCountry)?catalog.defaultCountry:codes[0]);\n  $(\'countrySelect\').value=code;\n  $(\'rememberPreference\').checked=!!saved;\n  await loadProfile(code,saved?.locale);\n  $(\'countrySelect\').addEventListener(\'change\',e=>loadProfile(e.target.value,null).catch(showError));\n  $(\'languageSelect\').addEventListener(\'change\',e=>{applyLanguage(e.target.value);$(\'profileInfo\').querySelector(\'strong\').textContent=profileName(selectedProfile,e.target.value)+\' · \'+(selectedProfile.capabilities?.archaeologicalSearch||\'Country profile\')});\n  $(\'openAtlas\').addEventListener(\'click\',openSelected);\n }catch(e){showError(e)}\n}\nfunction showError(error){$(\'status\').textContent=\'Impossible de charger le profil territorial : \'+error.message;$(\'openAtlas\').disabled=true}\ndocument.addEventListener(\'DOMContentLoaded\',init);\n})();\n</script>\n</body></html>'

def build_community_page():
    return '<!doctype html>\n<html lang="fr"><head>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<meta name="theme-color" content="#14232b"><title>Monolith Community — Country profiles</title>\n<style>\n:root{color-scheme:dark;--bg:#101a20;--panel:#1b2b32;--line:#36515c;--text:#edf4f4;--muted:#b5c6c9;--gold:#d5aa70;--blue:#7cc6e5}\n*{box-sizing:border-box}html,body{margin:0;min-height:100%;font-family:system-ui,sans-serif;background:radial-gradient(ellipse at 50% -10%,#2d4851 0,#101a20 65%);color:var(--text)}\nmain{width:min(820px,calc(100% - 28px));margin:auto;padding:28px 0 40px}\nh1{font:500 clamp(32px,7vw,50px) Georgia,serif}.lead{color:var(--muted);line-height:1.6}.panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:19px;margin:15px 0}.panel h2{font-size:18px;color:var(--gold)}li{margin:9px 0;color:var(--muted);line-height:1.5}a{color:var(--blue)}.back{display:inline-block;text-decoration:none;border:1px solid var(--line);border-radius:9px;padding:11px 14px;margin-bottom:15px}\n</style></head><body><main>\n<a class="back" href="/assets/web/atlas-home.html">← Retour au sélecteur</a>\n<div id="fr">\n<div class="brand">MONOLITH · COMMUNITY</div><h1>Contribuer à un nouveau pays</h1>\n<p class="lead">Monolith est conçu pour accueillir de nouveaux profils territoriaux sans dupliquer le moteur de l\'application. À ce jour, seuls les profils France métropolitaine et Royaume-Uni sont déclarés actifs.</p>\n<section class="panel"><h2>Préparer un profil</h2><ol>\n<li>Définir le code ISO, le CRS, l\'emprise et les paramètres cartographiques.</li>\n<li>Documenter les fonds, services WMTS/WMS, données LiDAR et couvertures.</li>\n<li>Déclarer les sources archéologiques, les licences et les attributions.</li>\n<li>Construire une taxonomie locale fondée sur des conventions documentées.</li>\n<li>Fournir les traductions réellement disponibles et des tests reproductibles.</li>\n<li>Valider le profil avec le schéma JSON puis ouvrir une Pull Request.</li>\n</ol></section>\n<section class="panel"><h2>Règles de qualité</h2><ul>\n<li>Ne pas transposer les modèles ou métriques britanniques.</li><li>Ne pas présenter un tag OSM comme une confirmation archéologique.</li><li>Documenter la couverture réelle et la licence de chaque source.</li><li>Ne pas publier les coordonnées précises de sites sensibles.</li><li>Ne pas déclarer actif un profil incomplet ou non testé.</li>\n</ul></section>\n<p class="lead">Le paquet territorial installable depuis l\'application n\'est pas encore disponible. Les contributions passent actuellement par GitHub.</p>\n<a href="https://github.com/Jickssa/megalith-lidar/blob/feature/monolith-international-next/integrations/monolith-france/community/CONTRIBUTING-COUNTRIES.md">Guide complet de contribution GitHub ↗</a>\n</div>\n<div id="en" hidden>\n<div class="brand">MONOLITH · COMMUNITY</div><h1>Contribute a country</h1>\n<p class="lead">Monolith is designed for additional territory profiles without duplicating the application engine. Currently only Metropolitan France and the United Kingdom are marked active.</p>\n<section class="panel"><h2>Prepare a profile</h2><ol>\n<li>Define the ISO code, CRS, geographic extent and map settings.</li><li>Document basemaps, WMTS/WMS services, LiDAR datasets and coverage.</li><li>Declare archaeological sources, licences and attribution.</li><li>Build a local taxonomy based on documented conventions.</li><li>Provide translations that actually exist and reproducible tests.</li><li>Validate the profile against JSON Schema and open a Pull Request.</li>\n</ol></section>\n<section class="panel"><h2>Quality requirements</h2><ul>\n<li>Do not transfer British model scores or metrics.</li><li>Do not treat an OSM tag as archaeological confirmation.</li><li>Document coverage and licensing for each source.</li><li>Do not publish precise coordinates for sensitive sites.</li><li>Do not mark incomplete or untested profiles active.</li>\n</ul></section>\n<p class="lead">In-app installation of arbitrary country packages is not implemented yet. Contributions currently go through GitHub.</p>\n<a href="https://github.com/Jickssa/megalith-lidar/blob/feature/monolith-international-next/integrations/monolith-france/community/CONTRIBUTING-COUNTRIES.md">Full GitHub contribution guide ↗</a>\n</div>\n<script>\n(()=>{const p=new URLSearchParams(location.search);const en=p.get(\'lang\')===\'en-GB\';document.documentElement.lang=en?\'en-GB\':\'fr\';document.getElementById(\'fr\').hidden=en;document.getElementById(\'en\').hidden=!en;})();\n</script></main></body></html>'

def prepare_android_assets() -> None:
    docs_src = REPO_ROOT / "docs"
    leaflet_src = REPO_ROOT / "android" / "app" / "src" / "main" / "leaflet"
    web_out = REPO_ROOT / "android" / "app" / "src" / "main" / "assets" / "web"
    docs_out = web_out / "docs"
    leaflet_out = web_out / "leaflet"

    if web_out.exists():
        shutil.rmtree(web_out)
    docs_out.mkdir(parents=True, exist_ok=True)
    leaflet_out.mkdir(parents=True, exist_ok=True)

    # 1. Copy vendored Leaflet 1.9.4 assets
    shutil.copyfile(leaflet_src / "leaflet.css", leaflet_out / "leaflet.css")
    shutil.copyfile(leaflet_src / "leaflet.js", leaflet_out / "leaflet.js")

    # 2. Transform index.html for local offline WebView execution (no CDN, no GoatCounter)
    html = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    html = re.sub(
        r'<link\s+rel="stylesheet"\s+href="https://unpkg\.com/leaflet@1\.9\.4/dist/leaflet\.css"[^>]*/>',
        '<link rel="stylesheet" href="leaflet/leaflet.css" />',
        html,
    )
    html = re.sub(
        r'<script\s+src="https://unpkg\.com/leaflet@1\.9\.4/dist/leaflet\.js"[^>]*></script>',
        '<script src="leaflet/leaflet.js"></script>',
        html,
    )
    html = re.sub(
        r'\s*<script[^>]*data-goatcounter=[^>]*></script>',
        "",
        html,
    )
    (web_out / "index.html").write_text(html, encoding="utf-8")

    # 3. Compact and copy summary JSONs and static overlays
    summary_raw = json.loads((docs_src / "survey_summary.json").read_text(encoding="utf-8"))
    updated_utc = str(summary_raw.get("updated_at_utc") or "2026-01-01T00:00:00Z").strip()
    _write_compact_json(docs_out / "survey_summary.json", _compact_summary(summary_raw))

    for opt_json in ("roman_summary.json", "enclosure_summary.json"):
        src_p = docs_src / opt_json
        if src_p.exists():
            obj = json.loads(src_p.read_text(encoding="utf-8"))
            _write_compact_json(docs_out / opt_json, _compact_summary(obj))

    for copy_json in (
        "uk_counties.geojson",
        "roman_and_ancient_roads.geojson",
        "community_annotations.json",
    ):
        src_p = docs_src / copy_json
        if src_p.exists():
            obj = json.loads(src_p.read_text(encoding="utf-8"))
            _write_compact_json(docs_out / copy_json, obj)

    if (docs_src / "osmand_qr.svg").exists():
        shutil.copyfile(docs_src / "osmand_qr.svg", docs_out / "osmand_qr.svg")

    # 4. Deduplicate & compact candidate GeoJSONs while preserving 100% of tab features
    c_gj = json.loads((docs_src / "candidates.geojson").read_text(encoding="utf-8"))
    r_gj = json.loads((docs_src / "roman_candidates.geojson").read_text(encoding="utf-8"))
    e_gj = json.loads((docs_src / "enclosure_candidates.geojson").read_text(encoding="utf-8"))

    c_feats = [_compact_feature(f) for f in (c_gj.get("features") or [])]
    r_feats = [_compact_feature(f) for f in (r_gj.get("features") or [])]
    e_feats = [_compact_feature(f) for f in (e_gj.get("features") or [])]
    all_feats = c_feats + r_feats + e_feats

    known_winners = _deduplicate_features(
        [
            f
            for f in all_feats
            if (f.get("properties") or {}).get("context_category")
            in ("rediscovered_nhle_scheduled", "rediscovered_osm_archaeology")
        ],
        "known",
    )
    conf_winners = _deduplicate_features(
        [
            f
            for f in all_feats
            if (f.get("properties") or {}).get("context_category")
            == "flagged_modern_or_karst_confounder"
        ],
        "confounders",
    )

    c_unid = [
        f
        for f in c_feats
        if (f.get("properties") or {}).get("context_category") == "unidentified_candidate"
    ]
    r_unid = [
        f
        for f in r_feats
        if (f.get("properties") or {}).get("context_category") == "unidentified_candidate"
    ]
    e_unid = [
        f
        for f in e_feats
        if (f.get("properties") or {}).get("context_category") == "unidentified_candidate"
    ]

    _write_compact_json(
        docs_out / "candidates.geojson",
        {"type": "FeatureCollection", "features": c_unid + known_winners + conf_winners},
    )
    _write_compact_json(
        docs_out / "roman_candidates.geojson",
        {"type": "FeatureCollection", "features": r_unid},
    )
    _write_compact_json(
        docs_out / "enclosure_candidates.geojson",
        {"type": "FeatureCollection", "features": e_unid},
    )

    # 5. Generate pure-source OsmAnd .osf, .gpx, MapRoulette GeoJSON, and JOSM .osm in docs_out
    export_osmand_files(docs_out, updated_utc=updated_utc, include_obf=False)

    # MONOLITH_FRANCE_INTEGRATION_V2: module recopié après le nettoyage/rebuild des assets.
    france_src = REPO_ROOT / "integrations" / "monolith-france"
    if france_src.is_dir():
        france_out = web_out / "france"
        if france_out.exists():
            shutil.rmtree(france_out)
        for folder in ("web", "config", "docs"):
            shutil.copytree(france_src / folder, france_out / folder)
        leaflet_images = web_out / "leaflet" / "images"
        leaflet_images.mkdir(parents=True, exist_ok=True)
        for image_name in ("layers.png", "layers-2x.png", "marker-icon.png",
                           "marker-icon-2x.png", "marker-shadow.png"):
            shutil.copy2(france_src / "web" / "vendor" / "images" / image_name,
                         leaflet_images / image_name)
        # MONOLITH_ATLAS_HOME_V2: independent country and language selection.
        (web_out / "atlas-home.html").write_text(build_atlas_home(), encoding="utf-8")
        (web_out / "community-countries.html").write_text(build_community_page(), encoding="utf-8")
        for folder in ("countries", "languages"):
            source_folder = france_src / "config" / folder
            target_folder = web_out / "france" / "config" / folder
            if target_folder.exists():
                shutil.rmtree(target_folder)
            shutil.copytree(source_folder, target_folder)
        # MONOLITH_TERRITORY_HOMES_V1: separate French and British entry pages.
        territory_homes = {'france-home.html': '<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<meta name="theme-color" content="#14232b">\n<title>Monolith — Accueil France</title>\n<style>\n:root{color-scheme:dark;--bg:#101a20;--panel:#1b2b32;--line:#36515c;--text:#edf4f4;--muted:#b5c6c9;--gold:#d5aa70;--blue:#7cc6e5}\n*{box-sizing:border-box}\nhtml,body{margin:0;min-height:100%;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:radial-gradient(ellipse at 50% -10%,#2d4851 0,#101a20 65%);color:var(--text)}\nbody{min-height:100dvh;display:flex;flex-direction:column}\n.topbar{width:min(1040px,calc(100% - 32px));margin:0 auto;padding:22px 0;display:flex;align-items:center;justify-content:space-between;gap:12px}\n.brand{font-size:12px;letter-spacing:.18em;font-weight:800;color:var(--gold);white-space:nowrap}\n.back,.top-action,.secondary a{border:1px solid var(--line);border-radius:10px;padding:10px 13px;color:var(--text);text-decoration:none;font-size:13px;font-weight:650}\n.back{color:var(--muted)}\n.top-action{background:var(--gold);border-color:var(--gold);color:#172128;white-space:nowrap}\nmain{width:min(900px,calc(100% - 32px));margin:auto;flex:1;display:flex;flex-direction:column;justify-content:center;padding:30px 0 42px}\n.kicker{font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);font-weight:800}\nh1{font-family:Georgia,"Iowan Old Style",serif;font-weight:500;font-size:clamp(34px,7vw,62px);line-height:1.06;max-width:780px;margin:13px 0 16px}\n.lead{max-width:720px;color:var(--muted);font-size:clamp(15px,2vw,18px);line-height:1.65;margin:0}\n.features{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:34px 0 30px}\n.feature{background:linear-gradient(145deg,rgba(255,255,255,.05),transparent 70%),var(--panel);border:1px solid var(--line);border-radius:14px;padding:17px 16px;min-height:112px}\n.feature strong{display:block;font-size:14px;margin-bottom:7px;color:var(--text)}\n.feature span{display:block;color:var(--muted);font-size:12px;line-height:1.5}\n.secondary{display:flex;flex-wrap:wrap;gap:10px}\n.secondary a{color:var(--blue)}\nfooter{text-align:center;padding:14px 16px 22px;color:#82969c;font-size:11px}\na:focus-visible{outline:3px solid var(--blue);outline-offset:3px}\n@media(max-width:640px){\n .topbar{width:calc(100% - 24px);padding:15px 0;flex-wrap:wrap}\n .brand{order:-1;width:100%}\n .back,.top-action{flex:1;text-align:center}\n main{width:calc(100% - 28px);padding:24px 0 30px}\n h1{font-size:clamp(34px,10vw,48px)}\n .features{grid-template-columns:1fr;gap:9px;margin:25px 0}\n .feature{min-height:0;padding:14px}\n .secondary a{flex:1;text-align:center}\n}\n</style>\n</head>\n<body>\n<header class="topbar">\n<a class="back" href="/assets/web/atlas-home.html">← Choisir un territoire</a>\n<span class="brand">MONOLITH · FRANCE</span>\n<a class="top-action" href="/assets/web/france/web/index.html">Ouvrir l’Atlas France →</a>\n</header>\n<main>\n<div class="kicker">France métropolitaine · cartographie de prospection</div>\n<h1>Atlas France</h1>\n<p class="lead">Cette page présente l’espace français ; la carte interactive est une interface distincte. Ouvre l’Atlas France ci-dessous pour accéder aux fonds IGN et OpenStreetMap, aux couches LiDAR HD, à la recherche géographique et au carnet de prospection.</p>\n<section class="features" aria-label="Fonctionnalités de l’Atlas France">\n<div class="feature"><strong>Cartographie IGN & OSM</strong><span>Plan IGN v2 et OpenStreetMap, avec recherche de lieux et d’adresses.</span></div>\n<div class="feature"><strong>Relief LiDAR HD</strong><span>Couches MNT, MNS et MNH lorsque la couverture est disponible.</span></div>\n<div class="feature"><strong>Carnet de prospection</strong><span>Observations locales, import et export GeoJSON.</span></div>\n</section>\n<nav class="secondary" aria-label="Navigation territoriale">\n<a href="/assets/web/atlas-home.html">Choisir un autre territoire</a>\n<a href="/assets/web/uk-home.html">Accueil britannique</a>\n</nav>\n</main>\n<footer>MONOLITH · cartographie française · données et observations à recouper</footer>\n</body>\n</html>\n', 'uk-home.html': '<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<meta name="theme-color" content="#14232b">\n<title>Monolith — Accueil Atlas UK</title>\n<style>\n:root{color-scheme:dark;--bg:#101a20;--panel:#1b2b32;--line:#36515c;--text:#edf4f4;--muted:#b5c6c9;--gold:#d5aa70;--blue:#7cc6e5}\n*{box-sizing:border-box}\nhtml,body{margin:0;min-height:100%;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:radial-gradient(ellipse at 50% -10%,#2d4851 0,#101a20 65%);color:var(--text)}\nbody{min-height:100dvh;display:flex;flex-direction:column}\n.topbar{width:min(1040px,calc(100% - 32px));margin:0 auto;padding:22px 0;display:flex;align-items:center;justify-content:space-between;gap:12px}\n.brand{font-size:12px;letter-spacing:.18em;font-weight:800;color:var(--gold);white-space:nowrap}\n.back,.top-action,.secondary a{border:1px solid var(--line);border-radius:10px;padding:10px 13px;color:var(--text);text-decoration:none;font-size:13px;font-weight:650}\n.back{color:var(--muted)}\n.top-action{background:var(--gold);border-color:var(--gold);color:#172128;white-space:nowrap}\nmain{width:min(900px,calc(100% - 32px));margin:auto;flex:1;display:flex;flex-direction:column;justify-content:center;padding:30px 0 42px}\n.kicker{font-size:11px;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);font-weight:800}\nh1{font-family:Georgia,"Iowan Old Style",serif;font-weight:500;font-size:clamp(34px,7vw,62px);line-height:1.06;max-width:780px;margin:13px 0 16px}\n.lead{max-width:720px;color:var(--muted);font-size:clamp(15px,2vw,18px);line-height:1.65;margin:0}\n.features{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:34px 0 30px}\n.feature{background:linear-gradient(145deg,rgba(255,255,255,.05),transparent 70%),var(--panel);border:1px solid var(--line);border-radius:14px;padding:17px 16px;min-height:112px}\n.feature strong{display:block;font-size:14px;margin-bottom:7px;color:var(--text)}\n.feature span{display:block;color:var(--muted);font-size:12px;line-height:1.5}\n.secondary{display:flex;flex-wrap:wrap;gap:10px}\n.secondary a{color:var(--blue)}\nfooter{text-align:center;padding:14px 16px 22px;color:#82969c;font-size:11px}\na:focus-visible{outline:3px solid var(--blue);outline-offset:3px}\n@media(max-width:640px){\n .topbar{width:calc(100% - 24px);padding:15px 0;flex-wrap:wrap}\n .brand{order:-1;width:100%}\n .back,.top-action{flex:1;text-align:center}\n main{width:calc(100% - 28px);padding:24px 0 30px}\n h1{font-size:clamp(34px,10vw,48px)}\n .features{grid-template-columns:1fr;gap:9px;margin:25px 0}\n .feature{min-height:0;padding:14px}\n .secondary a{flex:1;text-align:center}\n}\n</style>\n</head>\n<body>\n<header class="topbar">\n<a class="back" href="/assets/web/atlas-home.html">← Choisir un atlas</a>\n<span class="brand">MONOLITH · ROYAUME-UNI</span>\n<a class="top-action" href="/assets/web/index.html">Ouvrir l’Atlas UK →</a>\n</header>\n<main>\n<div class="kicker">Royaume-Uni · prospection archéologique et paysagère</div>\n<h1>Atlas UK</h1>\n<p class="lead">Cette page présente le territoire ; elle n’est pas la carte elle-même. Ouvre l’Atlas UK ci-dessous pour accéder à l’analyse LiDAR du relief, au contexte des marques de culture aériennes, aux cartes historiques de l’Ordnance Survey, aux données candidates et aux outils de terrain.</p>\n<section class="features" aria-label="Fonctionnalités de l’Atlas UK">\n<div class="feature"><strong>LiDAR à 1 m</strong><span>Analyse du terrain et vues diagnostiques multi-échelles en Angleterre.</span></div>\n<div class="feature"><strong>Cartes historiques</strong><span>Cartographie OS ancienne, inventaires patrimoniaux et recoupements OpenStreetMap.</span></div>\n<div class="feature"><strong>Exports de terrain</strong><span>Ressources GPX, GeoJSON et OsmAnd déjà disponibles.</span></div>\n</section>\n<nav class="secondary" aria-label="Navigation territoriale">\n<a href="/assets/web/atlas-home.html">Choisir un autre atlas</a>\n<a href="/assets/web/france-home.html">Accueil France</a>\n</nav>\n</main>\n<footer>MONOLITH · Prospection britannique · les indices doivent être vérifiés indépendamment</footer>\n</body>\n</html>\n'}
        for page_name, page_html in territory_homes.items():
            (web_out / page_name).write_text(page_html, encoding="utf-8")
        # MONOLITH_UK_ATLAS_NAV_V1: return to the common chooser without changing the source.
        uk_index = web_out / "index.html"
        uk_html = uk_index.read_text(encoding="utf-8")
        if "data-monolith-atlas-home" not in uk_html:
            uk_anchor = '      <a class="btn-link" href="https://github.com/GlassOnTin/megalith-lidar" target="_blank" rel="noopener" title="Source code, model checkpoints, and documentation (AGPL-3.0)">\n        GitHub ↗\n      </a>'
            uk_link = '      <a class="btn-link" href="/assets/web/atlas-home.html" data-monolith-atlas-home="true" title="Choose another atlas">Choose atlas ↗</a>\n      <a class="btn-link" href="/assets/web/france/web/index.html" data-monolith-france-atlas="true" title="Open the France Atlas">France Atlas ↗</a>\n'
            if uk_html.count(uk_anchor) != 1:
                raise RuntimeError("Unable to locate the unique UK header GitHub link for atlas navigation.")
            uk_index.write_text(uk_html.replace(uk_anchor, uk_link + uk_anchor, 1), encoding="utf-8")


if __name__ == "__main__":
    prepare_android_assets()
