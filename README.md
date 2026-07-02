# Manjaro Feed Reader

A lightweight GTK-based RSS feed reader written in Python.

This app loads feeds from a simple YAML config file (`feeds.yml`) and displays the latest items in a GTK window. It is designed to work well on Linux desktops with GTK 3 installed.

## Features

- GTK 3 desktop interface
- Configurable feed list via `feeds.yml`
- Displays the latest feed items for a selected RSS/Atom feed
- Opens feed entries in the default browser
- Simple, minimal dependencies

## Requirements

- Python 3
- `feedparser` Python package
- GTK 3 / PyGObject bindings (`python3-gi` on Debian/Ubuntu, `python-gobject` on Arch/Manjaro)

## Installation

1. Clone the repository:

```bash
git clone https://github.com/your-username/feed-reader-gtk.git
cd feed-reader-gtk
```

2. Install Python dependencies:

```bash
python3 -m pip install --user feedparser
```

3. Install GTK 3 bindings if they are not already installed.

### Debian/Ubuntu

```bash
sudo apt install python3-gi gir1.2-gtk-3.0
```

### Arch/Manjaro

```bash
sudo pacman -S python-gobject gtk3
```

## Usage

Run the reader from the repository directory:

```bash
python3 feed-parser.py
```

Or make the script executable and run it directly:

```bash
chmod +x feed-parser.py
./feed-parser.py
```

When the app opens, select a feed from the sidebar to load its latest items.

## Configuration

Feeds are defined in `feeds.yml`. The file supports a `title` and a `feeds` list.

Example:

```yaml
title: Manjaro Feed Reader
feeds:
  - name: Announcements
    url: https://forum.manjaro.org/c/announcements.rss
  - name: Stable Updates
    url: https://forum.manjaro.org/c/announcements/stable-updates.rss
```

- `title`: window title text
- `name`: visible feed name in the sidebar
- `url`: RSS/Atom feed URL

## Customization

You can update `feeds.yml` with your own RSS feed URLs, add or remove entries, and change the app title.

## Troubleshooting

- If the app fails to start, verify GTK 3 and `python3-gi` are installed.
- If feed items do not appear, check the feed URL and network connectivity.

## License

This project is released under the MIT License.
