# Zaim Tech EXIF GUI

Zaim Tech EXIF is a cross-platform app for viewing and editing image EXIF metadata. It runs locally, so you can inspect and update photo details without uploading images to an online service.

## Download

[Get the latest release](https://github.com/zaim-tech/Zaim-EXIF/releases/latest)

Choose the download for your platform from the release assets. The release page also shows the available file types and version.

## What it can do

- Preview a selected image.
- Browse its EXIF tags, such as camera details, timestamps, and image settings.
- Edit or remove metadata tags.
- View GPS coordinates and open the location in Google Maps when location data is present.
- Export the edited image with its updated metadata.
- Choose a light or dark theme.

- 
# ZAIM-EXIF Terminal (termux)

A small interactive terminal tool for viewing and editing EXIF metadata in JPEG images. It can display tags, add or edit tags, delete tags, show GPS coordinates, and export an edited copy.

## Requirements

- Python 3
- Git
- A JPEG image containing EXIF metadata

## Installation

Clone the project and enter its folder:

```sh
git clone https://github.com/zaim-tech/Zaim-EXIF.git
cd Zaim-EXIF
```

### Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

If PowerShell blocks environment activation, open Command Prompt and use:

```bat
.venv\Scripts\activate.bat
py -m pip install -r requirements.txt
```

### macOS and Linux

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

On Debian or Ubuntu, if Python reports that `venv` is unavailable, install it with `sudo apt install python3-venv` and create the environment again.

### Android (Termux)

Install Termux from F-Droid or its official GitHub releases, then run:

```sh
pkg update
pkg install python git
 git clone https://github.com/zaim-tech/Zaim-EXIF.git
cd Zaim-EXIF
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

To access photos stored outside Termux, run `termux-setup-storage` once and grant access when Android prompts you. Shared storage is then available under `~/storage/shared/`.

## Usage

Activate the virtual environment if it is not already active, then run the script with the image path:

```sh
python zaim-exif.py /path/to/photo.jpg
```

On Windows, use `py` in place of `python` if needed:

```powershell
py zaim-exif.py "C:\Users\YourName\Pictures\photo.jpg"
```

Example for Termux:

```sh
python zaim-exif.py ~/storage/shared/DCIM/Camera/photo.jpg
```

The interactive menu provides these actions:

1. View the image's EXIF tags.
2. Add or edit a tag by entering its tag name and value.
3. Delete a tag by entering its name.
4. Display GPS coordinates and a Google Maps link when location tags are present.
5. Export the edited image. By default, the output is named `<original>_edited.<extension>` beside the source image; you can enter another output path.
0. Exit.

The program does not save edits until you choose **Export image**. Use an image with EXIF metadata; images without it cannot be edited by this tool.

## Benefits

- **Private:** Images are processed in the app rather than uploaded to a service.
- **Convenient:** View and edit metadata in one place.
- **Portable:** Builds are provided for supported desktop and mobile platforms.
- **Open source:** The project is available on [GitHub](https://github.com/zaim-tech/Zaim-EXIF).

## About

Made by **Zaim Sheali**.

- [GitHub](https://github.com/zaim-tech)
- [Instagram](https://www.instagram.com/king_zaim001/)
- [Website](https://zaim-tech-msa.pages.dev)
