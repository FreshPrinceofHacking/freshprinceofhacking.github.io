# Hella Hacks redesign

A second design for the blog, built from the same posts and images as the Minimal Mistakes site.
Nothing in the Jekyll setup was removed, so either design can be the live one.

## Which design is live

Settings → Pages → Source:

- **Deploy from a branch**: the original Minimal Mistakes site, built by Jekyll as before.
- **GitHub Actions**: this redesign, built by `.github/workflows/redesign.yml`. After switching to it,
  open the Actions tab, pick "Hella Hacks redesign" and click "Run workflow" once.

## Writing a post

Add a Markdown file to `_posts/` exactly as before. Both designs pick it up.
To put the post in a learning track, add its id to `TRACKS` near the top of `_redesign/build.py`.
The id is the file name without the date, lowercased, with spaces and symbols turned into `-`:
`2022-03-01-My-New-Post.md` → `my-new-post`. Posts left out of every track are listed as "Off track".

## Files

- `build.py`: reads `_config.yml`, `_posts/`, `_pages/`, `index.md` and `assets/`, writes the site
- `site.css`, `site.js`: the look, search, light/dark switch and read ticks
- The build also writes redirects from the old post addresses, a 404 page and `feed.xml`

To build it yourself: `pip install -r _redesign/requirements.txt`, then `python _redesign/build.py`.
The site lands in `_site_new/`, which git ignores.
