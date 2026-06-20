"""Command line interface and orchestration."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .client import extract_listings, fetch_html, search_url
from .config import Config
from .filtering import evaluate
from .models import Listing
from .notify import announce_match, format_listing
from .specs import extract_specs
from .storage import State


def _process(listings: list[Listing], device_type: str, cfg: Config) -> list[Listing]:
    out = []
    for lst in listings:
        if lst.device_type == "unknown":
            lst.device_type = device_type
        lst.specs = extract_specs(lst.text)
        lst.result = evaluate(lst, cfg)
        out.append(lst)
    return out


def _gather_live(cfg: Config, dump_dir: str | None) -> list[Listing]:
    all_listings: list[Listing] = []
    for query in cfg.queries:
        for term in query.terms:
            url = search_url(term)
            try:
                html = fetch_html(url)
            except Exception as exc:  # noqa: BLE001 - report and continue
                print(f"⚠  no se pudo descargar «{term}»: {exc}", file=sys.stderr)
                print("   Sugerencia: guarda la página con Ctrl+S y usa --from-file.",
                      file=sys.stderr)
                continue
            if dump_dir:
                p = Path(dump_dir) / f"{query.name}_{term}.html"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(html)
                print(f"   guardado HTML en {p}")
            found = extract_listings(html)
            if not found:
                print(f"⚠  «{term}»: 0 anuncios extraídos (¿estructura nueva? usa --dump "
                      "y compártelo).", file=sys.stderr)
            all_listings += _process(found, query.device_type, cfg)
    return all_listings


def _gather_files(paths: list[str], device_type: str, cfg: Config) -> list[Listing]:
    all_listings: list[Listing] = []
    for path in paths:
        html = Path(path).read_text(errors="replace")
        found = extract_listings(html)
        print(f"   {path}: {len(found)} anuncios extraídos")
        all_listings += _process(found, device_type, cfg)
    return all_listings


def run_once(args, cfg: Config) -> int:
    if args.from_file:
        listings = _gather_files(args.from_file, args.device_type, cfg)
    else:
        listings = _gather_live(cfg, args.dump)

    matches = [l for l in listings if l.result and l.result.passed]
    matches.sort(key=lambda l: (l.result.score, -(l.price_chf or 9e9)), reverse=True)

    state = State(cfg.state_path)
    new_matches = [l for l in matches if state.is_new(l.id)]
    to_show = matches if args.show_all_matches else new_matches

    print(f"\n{'='*60}")
    print(f"  {len(listings)} anuncios analizados · {len(matches)} cumplen criterios · "
          f"{len(new_matches)} nuevos")
    print(f"{'='*60}\n")

    for lst in to_show:
        if args.no_notify or not state.is_new(lst.id):
            print(format_listing(lst))
            print()
        else:
            announce_match(lst)
        state.mark_seen(lst.id)

    if args.show_rejected:
        rejected = [l for l in listings if l.result and not l.result.passed]
        if rejected:
            print(f"\n--- descartados ({len(rejected)}) ---")
            for lst in rejected[:40]:
                print(format_listing(lst))

    state.save()
    return 0 if matches else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ricardo-tracker",
        description="Rastrea ricardo.ch en busca de portátiles/PCs que cumplan tus criterios.",
    )
    p.add_argument("-c", "--config", help="ruta a config.toml")
    p.add_argument("--from-file", nargs="+", metavar="HTML",
                   help="analiza páginas guardadas (Ctrl+S) en vez de descargar")
    p.add_argument("--device-type", choices=["laptop", "desktop"], default="laptop",
                   help="tipo de dispositivo para los archivos de --from-file (def: laptop)")
    p.add_argument("--dump", metavar="DIR",
                   help="guarda el HTML descargado en DIR (para depurar el parser)")
    p.add_argument("--strict", action="store_true",
                   help="descarta anuncios con specs desconocidas")
    p.add_argument("--show-all-matches", action="store_true",
                   help="muestra todas las coincidencias, no solo las nuevas")
    p.add_argument("--show-rejected", action="store_true",
                   help="muestra también los anuncios descartados y el porqué")
    p.add_argument("--no-notify", action="store_true", help="no usar notify-send")
    p.add_argument("--interval", type=int, metavar="SEG",
                   help="repetir cada N segundos (modo vigilancia)")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    cfg = Config.load(args.config)
    if args.strict:
        cfg.strict = True

    if args.interval:
        print(f"🔁 Vigilando cada {args.interval}s (Ctrl+C para salir)\n")
        try:
            while True:
                run_once(args, cfg)
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\n👋 Detenido.")
            return 0
    return run_once(args, cfg)


if __name__ == "__main__":
    raise SystemExit(main())
