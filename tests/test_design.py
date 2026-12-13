"""Design tokens: contrast floors and the Qt layer (skipped where PySide6 is not installed)."""

import os
import unittest

from plumbnote_common import design


class TokenTests(unittest.TestCase):
    def test_every_app_accent_meets_aa_in_both_themes(self):
        for app_id in design.APP_ACCENTS:
            for theme in ("dark", "light"):
                p = design.palette(theme, app_id)
                with self.subTest(app=app_id, theme=theme):
                    self.assertGreaterEqual(design.contrast(p.accent, p.text_on_accent), 4.5)   # button label
                    self.assertGreaterEqual(design.contrast(p.accent, p.bg_surface), 4.5)       # accent text
                    self.assertGreaterEqual(design.contrast(p.accent, p.accent_soft), 4.5)      # info badge

    def test_text_and_status_colours_meet_aa(self):
        for theme in ("dark", "light"):
            p = design.palette(theme)
            for field in ("text_primary", "text_secondary", "text_muted"):
                for bg in (p.bg_window, p.bg_surface, p.bg_surface_alt, p.bg_sidebar):
                    with self.subTest(theme=theme, field=field, bg=bg):
                        self.assertGreaterEqual(design.contrast(getattr(p, field), bg), 4.5)
            for tone in ("success", "warning", "danger", "neutral"):
                with self.subTest(theme=theme, tone=tone):   # badge text on its own tint
                    self.assertGreaterEqual(design.contrast(getattr(p, tone), getattr(p, tone + "_soft")), 4.5)

    def test_unknown_app_and_theme_fall_back(self):
        self.assertEqual(design.palette("nonsense").name, "dark")
        self.assertEqual(design.accent_for("not-an-app", "dark"), design.APP_ACCENTS["plumbnote"][0])
        self.assertEqual(design.palette("light", accent="#000000").accent, "#000000")

    def test_colour_maths(self):
        self.assertAlmostEqual(design.contrast("#000000", "#ffffff"), 21.0, places=1)
        self.assertEqual(design.mix("#000000", "#ffffff", 0.5), "#808080")
        with self.assertRaises(ValueError):
            design.mix("#fff", "#000000", 0.5)


try:
    import PySide6  # noqa: F401
except ImportError:  # pragma: no cover - the Qt layer is an optional extra
    PySide6 = None


@unittest.skipIf(PySide6 is None, "PySide6 not installed")
class QtLayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_apply_theme_resolves_and_styles(self):
        from plumbnote_common import qt as pn
        self.assertEqual(pn.apply_theme(self.app, "light", "plumbgate"), "light")
        self.assertIn(design.accent_for("plumbgate", "light"), self.app.styleSheet())
        self.assertIn(pn.resolve_theme("system"), ("dark", "light"))
        self.assertEqual(pn.resolve_theme("dark"), "dark")

    def test_apply_theme_clears_the_old_stylesheet_first(self):
        # Swapping one stylesheet straight for another crashed PlumbGate's GUI tests (Qt access
        # violation in the repolish); apply_theme must clear the old sheet before setting a new one.
        from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget
        from plumbnote_common import qt as pn

        class Recorder:
            def __init__(self, app):
                self.app, self.calls = app, []
            def __getattr__(self, name):
                return getattr(self.app, name)
            def setStyleSheet(self, sheet):
                self.calls.append(sheet)
                self.app.setStyleSheet(sheet)

        root = QWidget()
        layout = QVBoxLayout(root)
        for i in range(300):
            layout.addWidget(QPushButton(str(i)))
        root.show()
        pn.apply_theme(self.app, "dark", "plumbgate")
        rec = Recorder(self.app)
        pn.apply_theme(rec, "light", "plumbgate")
        self.app.processEvents()
        self.assertEqual(rec.calls[0], "")
        self.assertIn(design.accent_for("plumbgate", "light"), rec.calls[-1])
        self.assertEqual(len(rec.calls), 2)
        root.close()

    def test_apply_theme_accent_override(self):
        from plumbnote_common import qt as pn
        pn.apply_theme(self.app, "light", "plumbgate", accent=("#34d399", "#047857"))
        self.assertIn("#047857", self.app.styleSheet())
        pn.apply_theme(self.app, "dark", "plumbgate", accent="#34d399")
        self.assertIn("#34d399", self.app.styleSheet())

    def test_primary_button_has_a_focus_ring(self):
        from plumbnote_common.qt.style import build_stylesheet
        self.assertIn('QPushButton[variant="primary"]:focus', build_stylesheet(design.palette("dark")))

    def test_bundled_fonts_and_icons_load(self):
        from plumbnote_common import qt as pn
        families = pn.load_fonts()
        self.assertIn("Inter", families)
        self.assertIn("JetBrains Mono", families)
        for name in pn.icon_names():
            with self.subTest(icon=name):
                self.assertFalse(pn.icon_pixmap(name, "#ffffff", 16).isNull())
        with self.assertRaises(KeyError):
            pn.icon_pixmap("no-such-icon", "#ffffff")

    def test_stylesheet_names_one_font_family(self):
        # A fallback list in QSS makes Qt enumerate every system font at startup.
        import re
        from plumbnote_common.qt.style import build_stylesheet
        families = re.findall(r"font-family:([^;]+);", build_stylesheet(design.palette("dark")))
        self.assertTrue(families)
        self.assertTrue(all("," not in f for f in families), families)

    def test_components_build(self):
        from plumbnote_common.qt.widgets import Banner, EmptyState, Spinner
        empty = EmptyState("inbox", "Nothing here", "Add one to start.", "Add")
        self.assertTrue(empty.action.isVisibleTo(empty))
        banner = Banner("danger", "Could not reach GitHub.", "Retry")
        self.assertEqual(banner.property("tone"), "danger")
        spin = Spinner()
        spin.start()
        self.assertTrue(spin.is_spinning())
        spin.stop()
        self.assertFalse(spin.isVisibleTo(spin.parentWidget()) if spin.parentWidget() else spin.isVisible())


if __name__ == "__main__":
    unittest.main()
