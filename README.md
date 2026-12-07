# yt-dlp-plugins

Some personal yt-dlp plugins.

## Extractors

Extractors for six sites:

- `chineseav.py` - https://chineseav.net

  For a given generic video URL (e.g. `https://chineseav.net/{slug}/`) this extractor finds the .m3u8 playlist URL to download, and finds and sets the video title, description, and thumbnail.

  The title, description and image are found in the page `<meta>` properties `og:title`, `og:description`, `og:image`, respectively. The .m3u8 URL can be found in the `src` attribute of `div.entry-content iframe` or in the content attribute of `div.entry-content meta[itemprop="embedUrl"]`. The title, description, and thumbnail are also at `div.entry-content :where(meta[itemprop="name"], meta[itemprop="description"], meta[itemprop="thumbnailUrl"])`.

- `pmvhaven.py` - https://pmvhaven.com

  For a given generic video URL (e.g. `https://pmvhaven.com/video/{slug}`) this extractor finds the direct .mp4 video URL to download, and finds and sets the video title, description, and thumbnail.

  The title, description and image are found in the page `<meta>` properties `og:title`, `og:description`, `og:image`, respectively (though for this site the page `<title>` should be preferred). The .mp4 video is found on the pages `__NUXT_DATA__`. Here is some javascript to extract it:

  ```javascript
  var ndat = document.getElementById('__NUXT_DATA__');
  var narr = JSON.parse(ndat.innerText);
  var url = narr.find((el) => typeof el === "string" && el.endsWith('.mp4'));
  ```

- `javopen.py` - https://javopen.co

  For a given generic video URL (e.g. `https://javopen.co/video/{slug}/`), this extractor finds the download URL and sets the relevant metadata.

  The video iframe is hidden behind the site's anti-bot check: `div#sys-data-vault textarea#raw-payload` holds a base64-encoded `<iframe>` whose `src` is a streamdesi.com embed page. The embed page contains an [aaencode][aaencode]-obfuscated script (itself containing a Dean Edwards packed payload) that sets `window` config values (`apx`, `kaken`, `__ts`, `__nc`, `__sg`). The extractor POSTs `kaken` to the API URL (`atob(apx)` with `-config` removed) with the `X-Ts`/`X-Nc`/`X-Sg` headers, then decrypts the response (AES-256-CBC, PBKDF2-SHA256 key derived from `__ts`/`__nc`) to get the video sources JSON (HLS URL, title, poster, subtitle tracks). The page `<meta>` properties `og:title`, `og:description`, `og:image` provide metadata fallbacks; categories, uploader and upload date come from the `.video-details` block.

- `18jav.py` - https://18jav.tv

  For a given video URL (e.g. `https://18jav.tv/videos/{id}`) this extractor finds the .m3u8 playlist URL to download, and finds and sets the video title, description, thumbnail, categories, tags and upload date.

  The .m3u8 URL is in the inline script variable `var hlsUrl = "..."`. Note that the HLS CDN (`s7.hshdkshd.com`) rejects requests without a browser `User-Agent`, so one is sent with every request (page, playlist and segments via `http_headers`). The title, description and thumbnail come from the `og:title`, `og:description` and `og:image` `<meta>` properties; the video's own categories and tags are the `h5.tags` links inside `div.video-info` (`/categories/` vs `/tags/`), and the upload date is the `YYYY-MM-DD` in `div.info-header`.

- `xchina.py` - https://en.xchina.co

  For a given video URL (e.g. `https://en.xchina.co/video/{id}`) this extractor finds the .m3u8 playlist URL to download, and finds and sets the video title, description, thumbnail, categories, uploader, upload date, duration and subtitles.

  The .m3u8 URL is in the `data-src` attribute of `div#video-player` (e.g. `/hls/{id}/master.m3u8`), and the poster is in `data-poster`. The `data-vtt` attribute points to a WebVTT file: if its contents reference image sprites (`#xywh=`) it is exposed as a storyboard, otherwise as a subtitle track. The title is the page `h1` (without the ID `<span>`); description and thumbnail come from `og:description`/`og:image`; duration and upload date come from the `VideoObject` JSON-LD (`duration`, `uploadDate`); the video's categories are the `/video-category/` links and the uploader is the first `/video-series/` link.

- `huangguo.py` - https://huangguo.video

  For a given video URL (e.g. `https://huangguo.video/video/{id}`) this extractor finds the .m3u8 playlist URL to download, and finds and sets the video title, description, thumbnail, tags, upload date and duration. A series URL (e.g. `https://huangguo.video/series/{id}`) is extracted as a playlist of all its episodes: the `a.series-ep-chip` links in `div.series-ep-grid` (listed newest first, re-sorted ascending by episode number), with the series title from the page `h1` and description from `og:description`. Any subdomain works, including the English `en.` mirror whose upload date labels are localized (`Dec 2026` and `Publish` instead of `2026年12月` and `发布`).

  The .m3u8 URL is in the `data-hls` attribute of `div.player-shell` (e.g. `/uploads/content/video/{nid}/master.m3u8`), and the poster fallback is in `data-poster`. The playlist endpoints under `/uploads/` reject requests without the browser `Sec-Fetch-Dest`/`Sec-Fetch-Mode`/`Sec-Fetch-Site` headers hls.js sends, so they are sent with every request (playlists, AES-128 key and CDN segments). The title is the page `h1.gallery-title`; description and thumbnail come from `og:description`/`og:image`; the duration is the `H:MM` `span.badge`; the video's tags are the `a.plot-tag` links; the upload date combines the year-month in `div.uploader-row` (e.g. `2026年12月`) with the month-day in the `发布` stat item (e.g. `12-07`).


## Structure

This is a Python project setup and managed by `uv`, while still following the required yt-dlp plugin module structure described [here][installing-plugins] and [here][add-new-site], and as seen in [yt-dlp/yt-dlp-sample-plugins][sample-plugins].

`yt_dlp_plugins` is a namespace package containing the extractors:

```
yt_dlp_plugins/
└── extractor/
    ├── 18jav.py
    ├── chineseav.py
    ├── huangguo.py
    ├── javopen.py
    ├── pmvhaven.py
    └── xchina.py
```

## Usage

Sync the project environment and invoke yt-dlp through `uv`. The local namespace package is installed into the environment and discovered automatically:

```shell
uv sync
uv run yt-dlp 'https://chineseav.net/{slug}/'
uv run yt-dlp 'https://pmvhaven.com/video/{slug}'
```

To install the plugins into another Python environment that already has yt-dlp, run `uv pip install .` with that environment active.

## Development

```shell
uv run pytest
uv run ruff format .
uv run ruff check .
uv run ty check yt_dlp_plugins
uv build
```

The tests use local HTML fixtures and do not make network requests.


[aaencode]: http://utf-8.jp/public/aaencode.html
[installing-plugins]: https://github.com/yt-dlp/yt-dlp/tree/55516e3#installing-plugins
[add-new-site]: https://github.com/yt-dlp/yt-dlp/blob/55516e3/CONTRIBUTING.md#adding-support-for-a-new-site
[sample-plugins]: https://github.com/yt-dlp/yt-dlp-sample-plugins
