"""Give every page of the website in docs/ the same top bar and footer.

    python scripts/site/build_pages.py

docs/index.html is written by hand and holds the top bar, the footer and the
small script in <head> that picks the theme. This copies those three parts:

* into install, releases and features, whose sources are the *.src.html files
  beside this script (with the marks @@HEAD@@, @@NAV@@ and @@FOOT@@);
* into docs/guide.html and docs/cli.html, which keep their own content.

So a change to the top bar or the footer is made once, in docs/index.html.
Nothing here runs when the site is published: GitHub Pages serves docs/ as it is.
"""
import io
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "docs")


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def piece(home, pattern, what):
    """The piece of docs/index.html that *pattern* finds, or stop and say which one is missing."""
    found = re.search(pattern, home, re.S)
    if not found:
        raise SystemExit("docs/index.html: no %s to copy" % what)
    return found.group(0)


def main():
    home = read(os.path.join(DOCS, "index.html"))
    head = piece(home, r"<script>\s*\(function \(\) \{\s*var d = document\.documentElement.*?</script>",
                "theme script in <head>")
    head += '\n<link rel="stylesheet" href="site.css">'
    nav = piece(home, r'<header class="nav">.*?</header>', "top bar")
    foot = piece(home, r'<footer class="foot">.*?</footer>', "footer")

    for name in ("install", "releases", "features"):
        page = read(os.path.join(HERE, name + ".src.html"))
        for mark, part in (("@@HEAD@@", head), ("@@NAV@@", nav), ("@@FOOT@@", foot)):
            if page.count(mark) != 1:
                raise SystemExit("%s.src.html: the mark %s must be there once" % (name, mark))
            page = page.replace(mark, part)
        write(os.path.join(DOCS, name + ".html"), page)
        print("docs/%s.html" % name)

    for name in ("guide", "cli"):
        path = os.path.join(DOCS, name + ".html")
        page = read(path)
        # (a function as the replacement, so nothing in the copied text is read as a back-reference)
        page, navs = re.subn(r'<header class="nav">.*?</header>', lambda _: nav, page, count=1, flags=re.S)
        page, foots = re.subn(r'<footer class="foot">.*?</footer>', lambda _: foot, page, count=1, flags=re.S)
        if navs != 1 or foots != 1:
            raise SystemExit("docs/%s.html: no top bar or footer to replace" % name)
        write(path, page)
        print("docs/%s.html" % name)


if __name__ == "__main__":
    main()
