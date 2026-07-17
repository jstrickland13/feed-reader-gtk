#!/usr/bin/env python3

import os
import threading
import webbrowser
import feedparser
import yaml
import time
import gi

# Initialize GTK 3
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib, Gdk, Gio

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "feeds.yml")
MAX_FEED_ITEMS = 25

class ManjaroRSSAppWindow(Gtk.ApplicationWindow):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.config = self.load_config()
        self.feeds = self.config.get("feeds", [])
        self.title_text = self.config.get("title", "Manjaro Feed Reader")

        # Store the currently selected feed
        self.current_feed = None

        # Set window properties
        self.set_default_size(900, 650)

        # Create and set the HeaderBar
        self.header_bar = Gtk.HeaderBar()
        self.header_bar.set_show_close_button(True)
        self.header_bar.props.title = self.title_text
        self.set_titlebar(self.header_bar)

        # Add a refresh button to the header
        refresh_button = Gtk.Button.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        refresh_button.connect("clicked", self.on_refresh_clicked)
        self.header_bar.pack_end(refresh_button)

        # Main layout will be a series of resizable panes
        main_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        self.add(main_paned)

        self.load_styles()

        left_panel = self._create_left_panel()
        main_paned.pack1(left_panel, resize=False, shrink=False)

        # The right side of the main pane is another paned widget for middle/right
        content_paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        main_paned.pack2(content_paned, resize=True, shrink=False)

        middle_panel = self._create_middle_panel()
        content_paned.pack1(middle_panel, resize=True, shrink=False)

        right_panel = self._create_right_panel()
        content_paned.pack2(right_panel, resize=True, shrink=False)

        self.show_all()

        self.populate_feed_list()

        if self.feeds:
            first_feed = self.feeds[0]
            self.select_feed(first_feed)

        main_paned.set_position(260)
        content_paned.set_position(350)

    def _create_left_panel(self):
        left_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        left_panel.set_size_request(260, -1)

        left_scrolled = Gtk.ScrolledWindow()
        left_scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        left_panel.pack_start(left_scrolled, True, True, 0)

        self.feed_list_box = Gtk.ListBox()
        self.feed_list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.feed_list_box.connect("row-selected", self.on_feed_selected)
        left_scrolled.add(self.feed_list_box)
        return left_panel

    def _create_middle_panel(self):
        middle_panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        self.spinner = Gtk.Spinner()
        self.spinner.set_property("height-request", 50)
        middle_panel.pack_start(self.spinner, False, False, 0)

        middle_scrolled = Gtk.ScrolledWindow()
        middle_scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        middle_panel.pack_start(middle_scrolled, True, True, 0)

        self.content_list_box = Gtk.ListBox()
        self.content_list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.content_list_box.connect("row-selected", self.on_item_selected)
        middle_scrolled.add(self.content_list_box)
        return middle_panel

    def _create_right_panel(self):
        right_panel = Gtk.ScrolledWindow()
        right_panel.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.content_view = Gtk.TextView()
        self.content_view.set_editable(False)
        self.content_view.set_cursor_visible(False)
        self.content_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        right_panel.add(self.content_view)
        return right_panel

    def load_styles(self):
        css_provider = Gtk.CssProvider()
        css = b"""
        .link-button {
            background: none;
            border: none;
            padding: 0;
        }
        textview {
            padding: 12px;
            font-size: 1.1em;
        }
        """
        css_provider.load_from_data(css)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def load_config(self, config_path=DEFAULT_CONFIG_PATH):
        try:
            with open(config_path, "r", encoding="utf-8") as handle:
                config = yaml.safe_load(handle)
                if not isinstance(config, dict):
                    raise yaml.YAMLError("Root of YAML file is not a dictionary.")
                return config
        except (FileNotFoundError, yaml.YAMLError) as e:
            return {"title": "Manjaro Feed Reader (Error)", "feeds": [{"name": f"Error loading config: {e}", "url": ""}]}

    def populate_feed_list(self):
        for feed in self.feeds:
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=feed["name"])
            label.set_xalign(0.0)
            label.set_margin_start(8)
            label.set_margin_end(8)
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
            self.current_feed = feed
            self.header_bar.set_subtitle(feed['name'])
            self.load_feed(feed)

    def on_refresh_clicked(self, widget):
        if self.current_feed:
            self.load_feed(self.current_feed)

    def load_feed(self, feed):
        self.clear_content()
        self.spinner.start()
        self.spinner.show()

        threading.Thread(target=self.fetch_rss_data, args=(feed["url"],), daemon=True).start()

    def fetch_rss_data(self, url):
        try:
            data = feedparser.parse(url)
            if data.bozo:
                # bozo=1 indicates a potential problem with the feed
                bozo_exception = data.get("bozo_exception", "Malformed feed data")
                raise Exception(str(bozo_exception))
            GLib.idle_add(self.populate_ui, data.entries)
        except Exception as e:
            # Ensure the error message is a string
            error_message = str(e) if e else "An unknown error occurred"
            GLib.idle_add(self.show_error, error_message)

    def clear_content(self):
        for child in list(self.content_list_box.get_children()):
            self.content_list_box.remove(child)
        self.content_view.get_buffer().set_text("")

    def populate_ui(self, entries):
        self.clear_content()
        self.spinner.stop()
        self.spinner.hide()

        if not entries:
            self.show_error("No update items found.")
            return

        # Sort entries by date, descending.
        # Use published_parsed or updated_parsed, whichever is available.
        # Entries without a date are sorted to the bottom.
        def get_sort_key(entry):
            return entry.get("published_parsed") or entry.get("updated_parsed") or time.gmtime(0)

        sorted_entries = sorted(entries, key=get_sort_key, reverse=True)

        for entry in sorted_entries[:MAX_FEED_ITEMS]:
            row = self._create_feed_item_row(entry)
            self.content_list_box.add(row)

        self.content_list_box.show_all()

    def _format_date(self, entry):
        if "published_parsed" in entry and entry.published_parsed:
            return time.strftime("%b %d, %Y", entry.published_parsed)
        elif "updated_parsed" in entry and entry.updated_parsed:
            return time.strftime("%b %d, %Y", entry.updated_parsed)
        return "Unknown Date"

    def _create_feed_item_row(self, entry):
        row = Gtk.ListBoxRow()

        row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        row_box.set_border_width(12)

        entry_url = entry.get("link")
        title_text = GLib.markup_escape_text(entry.title or "Untitled item")

        title_label = Gtk.Label(xalign=0.0)
        title_label.set_markup(f"<b>{title_text}</b>")
        title_label.set_line_wrap(True)

        if entry_url:
            title_widget = Gtk.Button()
            title_widget.get_style_context().add_class("link-button")
            title_widget.add(title_label)
            title_widget.connect("clicked", lambda _, url=entry_url: webbrowser.open(url))
        else:
            title_widget = title_label

        date_text = self._format_date(entry)
        date_label = Gtk.Label(label=date_text)
        date_label.set_xalign(0.0)
        date_label.set_opacity(0.6)

        row_box.pack_start(title_widget, False, False, 0)
        row_box.pack_start(date_label, False, False, 0)
        row.add(row_box)

        if entry_url:
            row.set_activatable(True)
            row.connect("activate", lambda _, url=entry_url: webbrowser.open(url))

        row.entry_data = entry

        return row

    def show_error(self, message):
        self.clear_content()
        self.spinner.stop()
        self.spinner.hide()
        error_label = Gtk.Label(label=f"Error loading feed:\n{message}")
        error_label.set_margin_top(20)
        error_label.set_margin_bottom(20)
        self.content_list_box.add(error_label)
        self.content_list_box.show_all()

    def on_item_selected(self, list_box, row):
        if row is None or not hasattr(row, 'entry_data'):
            return

        entry = row.entry_data
        # Find the best content available, preferring 'content' over 'summary'
        content_detail = next((c for c in entry.get("content", []) if c.type == 'text/html'), None)
        if content_detail:
            summary_html = content_detail.value
        else:
            summary_html = entry.get("summary", "No summary available for this item.")

        # Basic HTML tag stripping for cleaner text display
        import re
        clean_text = re.sub('<[^<]+?>', '', summary_html)

        text_buffer = self.content_view.get_buffer()
        text_buffer.set_text(clean_text)


class App(Gtk.Application):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, application_id="org.manjaro.feed-reader", **kwargs)
        self.window = None

    def do_activate(self):
        if not self.window:
            self.window = ManjaroRSSAppWindow(application=self)
        self.window.present()


if __name__ == "__main__":
    # This makes it so that we can run the application from the command line
    # and it will automatically be registered with the system.
    app = App()
    app.run(None)
