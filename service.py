from pathlib import Path

from pytincture import PytinctureConfig, create_app

HERE = Path(__file__).resolve().parent
app = create_app(
    PytinctureConfig(
        modules_path=str(HERE / "webapp"),
        default_application="overview",
        widget_public_index_allowlist=("wapyt==0.3.2",),
        browser_style_origins=("https://fonts.googleapis.com",),
        browser_font_origins=("https://fonts.gstatic.com",),
    )
)
