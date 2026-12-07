import importlib
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

# The module filename starts with a digit, so it cannot be imported with an
# import statement; importlib is used instead.
Jav18IE = importlib.import_module('yt_dlp_plugins.extractor.18jav').Jav18IE

URL = 'https://18jav.tv/videos/ID5201'
FORMATS = [{'url': 'https://cdn.example.test/playlist.m3u8', 'format_id': 'hls'}]
PLAYLIST = """#EXTM3U
#EXT-X-TARGETDURATION:7
#EXTINF:5.28,
0000.ts
#EXTINF:3.68,
0001.ts
#EXTINF:4.80,
0002.ts
#EXT-X-ENDLIST
"""


def extract(ydl, webpage):
    extractor = Jav18IE(ydl)

    def download_playlist(url, *args, **kwargs):
        return PLAYLIST, SimpleNamespace(url=url)

    with (
        patch.object(extractor, '_download_webpage', return_value=webpage),
        patch.object(extractor, '_download_webpage_handle', side_effect=download_playlist),
        patch.object(extractor, '_parse_m3u8_formats_and_subtitles', return_value=(FORMATS, {})) as extract_formats,
    ):
        info = extractor._real_extract(URL)
    return info, extract_formats


def test_extracts_hls_url_and_metadata(ydl):
    webpage = """
        <html><head>
            <meta property="og:url" content="https://18jav.tv/videos/ID5201">
            <meta property="og:type" content="video">
            <meta property="og:title" content="ID5201 Example title">
            <meta property="og:image" content="https://cdn.18jav.tv/storage/ID5201/preview.jpg">
            <meta property="og:description" content="ID5201 Example title">
        </head><body>
            <script>var hlsUrl = "https://cdn.example.test/playlist.m3u8";</script>
            <div class="video-info">
                <div class="info-header">ID5201 Example title 2025-09-09 61,652</div>
                <div class="text-center">
                    <h5 class="tags h6-md"><a href="https://18jav.tv/categories/taiwan-av">台灣AV</a></h5>
                    <h5 class="tags h6-md"><a href="https://18jav.tv/categories/uncensored">無碼解放</a></h5>
                    <h5 class="tags h6-md"><a href="https://18jav.tv/tags/girl">少女</a></h5>
                    <h5 class="tags h6-md"><a href="https://18jav.tv/tags/blowjob">口交</a></h5>
                </div>
            </div>
            <div class="sidebar">
                <a href="https://18jav.tv/tags/sidebar-tag">SidebarTag</a>
                <a href="https://18jav.tv/categories/sidebar-category">SidebarCategory</a>
            </div>
        </body></html>
    """

    info, extract_formats = extract(ydl, webpage)

    assert info == {
        'id': 'ID5201',
        'title': 'ID5201 Example title',
        'description': 'ID5201 Example title',
        'thumbnail': 'https://cdn.18jav.tv/storage/ID5201/preview.jpg',
        'categories': ['台灣AV', '無碼解放'],
        'tags': ['少女', '口交'],
        'upload_date': '20250909',
        'timestamp': 1757376000,
        'duration': 13.76,
        'formats': FORMATS,
        'http_headers': {'User-Agent': info['http_headers']['User-Agent']},
    }
    # Sidebar links must not leak into the video's own categories/tags.
    assert 'SidebarTag' not in info['tags']
    assert 'SidebarCategory' not in info['categories']
    # The browser User-Agent is required by the HLS CDN.
    assert info['http_headers']['User-Agent'].startswith('Mozilla/5.0')
    # The playlist document and resolved URL are passed to the m3u8 parser.
    assert extract_formats.call_args.args[:2] == (PLAYLIST, 'https://cdn.example.test/playlist.m3u8')


def test_rejects_page_without_hls_url(ydl):
    with pytest.raises(ExtractorError, match='No HLS URL found'):
        extract(ydl, '<html><body><div class="video-info">no player</div></body></html>')


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://18jav.tv/videos/ID5201', True),
        ('https://18jav.tv/videos/ID5201/', True),
        ('https://www.18jav.tv/videos/ID5201?foo=bar', True),
        ('https://18jav.tv/', False),
        ('https://18jav.tv/categories/taiwan-av', False),
        ('https://example.com/videos/ID5201', False),
    ],
)
def test_valid_url(url, expected):
    assert Jav18IE.suitable(url) is expected
