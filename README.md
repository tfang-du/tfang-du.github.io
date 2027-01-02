# 清水木鱼

Source for a small static site. The built pages are in `docs/`; open `docs/index.html` to preview.

## Rebuild

    python3 build.py

Needs Python 3.9 or later and nothing else. New or changed images are resized with `sips`, so add those on a Mac.

## Add an article

1. Make a folder in `content/`. Its name becomes the web address, for example `content/stop` becomes `/stop/`.
2. Add `article.md`. The first line is `# Title`. Put `[Image 1: note]` on its own line wherever an image goes. The first image is the cover.
3. Add PNG files to `images/` in that folder, named by number: `1-cover.png`, `2-chart.png`.
4. Add `meta.json` with the date, a one-line summary and alt text for each image. Copy `content/stop/meta.json` to start.
5. If the cover has words on it, add a version without words to `images/` and name it in `meta.json` as `cover`. The page shows that one, and image 1 is used only when the link is shared.
6. To show a figure as real text instead of a picture, add `figures.py` with a `FIGURES` entry for its number, as in `content/stop/figures.py`. It then needs no PNG, but still needs alt text.
7. Run the build command.

Photos can also go in with Markdown: `![note](images/photo.jpg)`, with alt text in `meta.json` under the file name. An italic line of its own under a picture is its caption, and one right under the title is the standfirst. Two more settings in `meta.json`, both optional: `untouched` publishes the image files exactly as they are, without smaller copies, and `focus` says which part of a tall cover photo to keep in view on the home page. Copy `content/kitchen-channel/` to start.

## Settings

In `site.json`:

- `url`: the public address of the site. While it is empty, share images, page URLs and canonical links are left out.
- `links`: profile addresses, shown on the About page. Empty ones are not shown.
- `goatcounter`: the code of a GoatCounter site, for example `mycode` for `mycode.goatcounter.com`. While it is empty, nothing is counted and there is no like button.

Each article ends with a share button. Its menu copies the address, opens the share pages of X and LinkedIn, or opens the share sheet of the reader's device where there is one. It needs `url`. The script is `share.js`.

Straight quotes in English articles are shown as curly ones; the Markdown is not changed.

Two older posts keep their original addresses with `path` in their `meta.json`. `earlier` puts them in the "Earlier writing" section, and `lang` marks their language.

The font is IBM Plex Sans, in `fonts/`: unmodified Latin files from IBM's `@ibm/plex-sans` 2.0.0 package, with its licence. Chinese text uses the reader's own system font.

The About text is in `content/about.md`. The avatar files are in `avatar/`: `avatar.avif` moves on the home page, `still.webp` is its first frame, and `full.webp` is the picture on the About page. All three have transparent backgrounds. Their description for screen readers is `avatar` in `site.json`.

With a GoatCounter code set, every page counts views, and articles count likes and choices in the share menu as the events `like/…`, `share-x/…`, `share-linkedin/…`, `copy-link/…` and `share-system/…`. Turn on "Allow adding visitor counts on your website" in the GoatCounter settings, or the like button shows no number. That setting lets anyone read the count of any page or event. To leave out your own visits, open any page once with `#toggle-goatcounter` at the end of its address. `goatcounter/count.js` is GoatCounter's own script (ISC licence), unmodified, from https://gc.zgo.at/count.js.

`sw.js` removes the service worker and saved pages left in visitors' browsers by an earlier site at the same address. Leave it in place.
