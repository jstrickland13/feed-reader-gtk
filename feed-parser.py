#!/usr/bin/env python3

import os
import threading
import webbrowser
import feedparser
import gi

# Initialize GTK 3
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib


class ManjaroRSSAppWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Manjaro Feed Reader")
        self.set_default_size(900, 650)
        self.connect("destroy", Gtk.main_quit)

        self.config = self.load_config()
        self.feeds = self.config.get("feeds", [])
        self.title_text = self.config.get("title", "Manjaro Feed Reader")
        self.set_title(self.title_text)

        # Main horizontal layout with feed selector on the left and content on the right.
        main_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        self.add(main_box)

        left_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        left_panel.set_size_request(260, -1)
        main_box.pack_start(left_panel, False, False, 0)

        left_header = Gtk.Label(label=f"<b>{self.title_text}</b>", use_markup=True)
        left_header.set_padding(10, 12)
        left_header.set_xalign(0.0)
        left_panel.pack_start(left_header, False, False, 0)

        left_scrolled = Gtk.ScrolledWindow()
        left_scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        left_panel.pack_start(left_scrolled, True, True, 0)

        self.feed_list_box = Gtk.ListBox()
        self.feed_list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.feed_list_box.connect("row-selected", self.on_feed_selected)
        left_scrolled.add(self.feed_list_box)

        right_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        main_box.pack_start(right_panel, True, True, 0)

        right_header = Gtk.Label(label="<b>Feed Items</b>", use_markup=True)
        right_header.set_padding(10, 12)
        right_header.set_xalign(0.0)
        right_panel.pack_start(right_header, False, False, 0)

        right_scrolled = Gtk.ScrolledWindow()
        right_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        right_panel.pack_start(right_scrolled, True, True, 0)

        self.content_list_box = Gtk.ListBox()
        self.content_list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        right_scrolled.add(self.content_list_box)

        self.show_all()
        self.populate_feed_list()

        if self.feeds:
            first_feed = self.feeds[0]
            self.select_feed(first_feed)

    def load_config(self):
        config_path = os.path.join(os.path.dirname(__file__), "feeds.yml")
        title = "Manjaro Feed Reader"
        feeds = []

        try:
            with open(config_path, "r", encoding="utf-8") as handle:
                for raw_line in handle:
                    line = raw_line.strip()
                    if not line or line.startswith("#"):
                        continue

                    if line == "feeds:":
                        continue

                    if line.startswith("title:"):
                        title = line.split(":", 1)[1].strip().strip('"\'')
                    elif line.startswith("- name:"):
                        name = line.split(":", 1)[1].strip().strip('"\'')
                        feeds.append({"name": name, "url": ""})
                    elif line.startswith("url:") and feeds:
                        feeds[-1]["url"] = line.split(":", 1)[1].strip().strip('"\'')
        except FileNotFoundError:
            return {"title": title, "feeds": [{"name": "Announcements", "url": "https://forum.manjaro.org/c/announcements.rss"}]}

        return {"title": title, "feeds": [feed for feed in feeds if feed.get("url")]}

    def populate_feed_list(self):
        for feed in self.feeds:
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=feed["name"])
            label.set_xalign(0.0)
            label.set_padding(8, 8)
            row.add(label)
            row.feed = feed
            self.feed_list_box.add(row)

        self.feed_list_box.show_all()

    def select_feed(self, feed):
        for child in self.feed_list_box.get_children():
            child_feed = getattr(child, "feed", None)
            if child_feed and child_feed["url"] == feed["url"]:
                self.feed_list_box.select_row(child)
                return

    def on_feed_selected(self, list_box, row):
        if row is None:
            return

        feed = getattr(row, "feed", None)
        if feed:
            self.load_feed(feed)

    def load_feed(self, feed):
        self.clear_content()

        loading_label = Gtk.Label(label=f"Fetching {feed['name']}...")
        loading_label.set_padding(0, 20)
        self.content_list_box.add(loading_label)
        self.show_all()

        threading.Thread(target=self.fetch_rss_data, args=(feed["url"],), daemon=True).start()

    def fetch_rss_data(self, url):
        try:
            feed = feedparser.parse(url)
            GLib.idle_add(self.populate_ui, feed.entries)
        except Exception as e:
            GLib.idle_add(self.show_error, str(e))

    def clear_content(self):
        for child in list(self.content_list_box.get_children()):
            self.content_list_box.remove(child)

    def populate_ui(self, entries):
        self.clear_content()

        if not entries:
            self.show_error("No update items found.")
            return

        for entry in entries[:15]:
            row = Gtk.ListBoxRow()

            row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            row_box.set_border_width(12)

            title_label = Gtk.Label()
            title_text = (entry.title or "Untitled item").replace("&", "&amp;")
            title_label.set_markup(f"<b>{title_text}</b>")
            title_label.set_xalign(0.0)
            title_label.set_line_wrap(True)

            date_text = entry.get("published", "Unknown Date")
            date_label = Gtk.Label(label=date_text)
            date_label.set_xalign(0.0)
            date_label.set_opacity(0.6)

            row_box.pack_start(title_label, False, False, 0)
            row_box.pack_start(date_label, False, False, 0)
            row.add(row_box)

            row.connect("activate", lambda widget, url=entry.link: webbrowser.open(url))
            self.content_list_box.add(row)

        self.show_all()

    def show_error(self, message):
        self.clear_content()
        error_label = Gtk.Label(label=f"Error loading feed:\n{message}")
        error_label.set_padding(0, 20)
        self.content_list_box.add(error_label)
        self.show_all()


if __name__ == "__main__":
    win = ManjaroRSSAppWindow()
    Gtk.main()
