"""Pure logic behind hooks/guide.py: load the data files, expand tokens and markers, render components, decorate HTML.

Nothing in this package imports MkDocs, so a port to another site generator replaces only the adapter.
"""


class GuideError(Exception):
    """A data, front matter, token, or marker problem that fails the build. The message names what to fix."""
