import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apigee import __version__

project = 'apigee-cli'
author = 'Matthew Delotavo'
copyright = '2020-2026, Matthew Delotavo'
release = __version__

extensions = ['sphinx.ext.autodoc', 'sphinx.ext.coverage', 'sphinx.ext.napoleon', 'sphinx_rtd_theme']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

html_theme = 'sphinx_rtd_theme'
html_title = f'Apigee CLI {release}'
html_theme_options = {'navigation_depth': 3, 'style_nav_header_background': '#12364a'}
html_static_path = ['_styles']
html_css_files = ['apigee.css']
