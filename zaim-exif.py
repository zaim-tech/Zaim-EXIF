
from __future__ import annotations

import argparse
import warnings
from pathlib import Path
from urllib.parse import quote

from colorama import Fore, Style, init
from exif import Image


init(autoreset=True)

BLUE = Fore.CYAN
GREEN = Fore.GREEN
YELLOW = Fore.YELLOW
RED = Fore.RED
MUTED = Fore.LIGHTBLACK_EX
RESET = Style.RESET_ALL
MAGENTA = Fore.MAGENTA
WHITE = Fore.WHITE
CYAN = Fore.LIGHTCYAN_EX
NEON = Fore.LIGHTGREEN_EX




def banner() -> None:
    green = f"{Fore.GREEN}{Style.BRIGHT}"
    print(f"{green}+--------------------------------------+")
    print(f"{green}|              ZAIM-EXIF               |")
    print(f"{green}|       IMAGE METADATA TERMINAL        |")
    print(f"{green}+--------------------------------------+")
    print(f"{green}Made by Zaim Sheali | Powered by Zaim Tech")
    print(f"{green}IG: king_zaim001 | GH: zaim-tech")
    


def load_image(path: Path) -> Image:
    if not path.is_file():
        raise FileNotFoundError(f"Image not found: {path}")
    with path.open("rb") as image_file:
        image = Image(image_file)
    if not image.has_exif:
        raise ValueError("This image does not contain EXIF metadata to edit.")
    return image


def display_tags(image: Image) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        tags = []
        for name in sorted(image.list_all()):
            try:
                tags.append((name, getattr(image, name)))
            except (AttributeError, KeyError, ValueError):
                continue
    if not tags:
        print(f"{YELLOW}No readable EXIF tags found.{RESET}")
        return
    print(f"\n{Style.BRIGHT}EXIF tags ({len(tags)}){RESET}")
    print(f"{MUTED}{'TAG':<38} VALUE{RESET}")
    print(f"{MUTED}{'─' * 78}{RESET}")
    for name, value in tags:
        print(f"{GREEN}{name:<38}{RESET} {value}")


def show_location(image: Image) -> None:
    try:
        lat_d, lat_m, lat_s = map(float, image.gps_latitude)
        lon_d, lon_m, lon_s = map(float, image.gps_longitude)
        latitude = lat_d + lat_m / 60 + lat_s / 3600
        longitude = lon_d + lon_m / 60 + lon_s / 3600
        if str(image.gps_latitude_ref).upper() == "S":
            latitude = -latitude
        if str(image.gps_longitude_ref).upper() == "W":
            longitude = -longitude
        maps_url = "https://www.google.com/maps/search/?api=1&query=" + quote(f"{latitude},{longitude}")
        print(f"\nPhoto location: {latitude:.6f}, {longitude:.6f}")
        print(f"Google Maps: {BLUE}{maps_url}{RESET}")
    except (AttributeError, KeyError, TypeError, ValueError):
        print(f"\n{MUTED}No GPS location found in this image.{RESET}")


def save_image(image: Image, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(image.get_file())
    print(f"{GREEN}Exported image: {output_path}{RESET}")


def interactive(image: Image, source_path: Path) -> None:
    while True:
        print(f"\n{CYAN}{Style.BRIGHT}╭─ TARGET: {WHITE}{source_path}{CYAN} ─╮{RESET}")
        print(f"{GREEN}[1]{NEON} View EXIF tags     {MAGENTA}[2]{CYAN} Add/edit a tag     {RED}[3]{YELLOW} Delete a tag{RESET}")
        print(f"{BLUE}[4]{CYAN} GPS location       {YELLOW}[5]{GREEN} Export image       {RED}[0]{WHITE} Exit{RESET}")
        choice = input(f"{NEON}{Style.BRIGHT}zaim-exif@local > {RESET}").strip()

        if choice == "1":
            display_tags(image)
        elif choice == "2":
            tag = input("Tag name (example: software): ").strip().lower()
            value = input("New value: ")
            try:
                setattr(image, tag, value)
                print(f"{GREEN}Updated {tag}. Export to save the change.{RESET}")
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                print(f"{RED}Could not update tag: {error}{RESET}")
        elif choice == "3":
            tag = input("Tag name to delete: ").strip().lower()
            try:
                delattr(image, tag)
                print(f"{GREEN}Deleted {tag}. Export to save the change.{RESET}")
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                print(f"{RED}Could not delete tag: {error}{RESET}")
        elif choice == "4":
            show_location(image)
        elif choice == "5":
            suggested = source_path.with_name(f"{source_path.stem}_edited{source_path.suffix}")
            raw_path = input(f"Export path [{suggested}]: ").strip()
            save_image(image, Path(raw_path).expanduser() if raw_path else suggested)
        elif choice == "0":
            return
        else:
            print(f"{YELLOW}Choose one of the listed options.{RESET}")


def main() -> int:
    parser = argparse.ArgumentParser(description="View and edit image EXIF metadata.")
    parser.add_argument("image", type=Path, help="Path to a JPEG image with EXIF metadata")
    args = parser.parse_args()
    banner()
    try:
        image = load_image(args.image.expanduser())
        print(f"{GREEN}Loaded {args.image}{RESET}")
        interactive(image, args.image.expanduser())
    except (OSError, ValueError) as error:
        print(f"{RED}Error: {error}{RESET}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
