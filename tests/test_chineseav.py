from types import SimpleNamespace
from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.chineseav import ChineseAVIE

URL = 'https://chineseav.net/example-video/'
FORMATS = [{'url': 'https://cdn.example.test/playlist.m3u8', 'format_id': 'hls'}]
PLAYLIST = """#EXTM3U
#EXT-X-TARGETDURATION:10
#EXTINF:9.5,
0000.ts
#EXTINF:1.5,
0001.ts
#EXT-X-ENDLIST
"""


def extract(ydl, webpage):
    extractor = ChineseAVIE(ydl)

    def download_playlist(url, *args, **kwargs):
        return PLAYLIST, SimpleNamespace(url=url)

    with (
        patch.object(extractor, '_download_webpage', return_value=webpage),
        patch.object(extractor, '_download_webpage_handle', side_effect=download_playlist),
        patch.object(extractor, '_parse_m3u8_formats_and_subtitles', return_value=(FORMATS, {})) as extract_formats,
    ):
        info = extractor._real_extract(URL)
    return info, extract_formats


def test_extracts_iframe_playlist_and_open_graph_metadata(ydl):
    webpage = """
        <html><head>
            <meta property="og:title" content="Example title">
            <meta property="og:description" content="Example description">
            <meta property="og:image" content="https://cdn.example.test/thumbnail.jpg">
            <meta property="og:image:width" content="200">
            <meta property="og:image:height" content="200">
            <meta property="og:image" content="https://cdn.example.test/thumbnail.jpg">
            <meta property="og:image:width" content="800">
            <meta property="og:image:height" content="443">
            <meta property="article:published_time" content="2026-11-26T18:18:13+08:00">
        </head><body>
            <div class="entry-content">
                <span itemprop="author"><meta itemprop="name" content="chineseav"></span>
                <iframe src="https://cdn.example.test/playlist.m3u8?token=a&amp;b=1"></iframe>
            </div>
            <div class="video-tags"><div class="tags-list">
                <a href="https://chineseav.net/category/example/" title="Example Category">Category</a>
                <a href="https://chineseav.net/category/chinese-porn/" title="Chinese Porn">Category</a>
                <a href="https://chineseav.net/tag/example/" title="Example Tag">Tag</a>
                <a href="https://chineseav.net/tag/beautiful-girl/" title="Beautiful Girl">Tag</a>
            </div></div>
        </body></html>
    """

    info, extract_formats = extract(ydl, webpage)

    assert info == {
        'id': 'example-video',
        'title': 'Example title',
        'description': 'Example description',
        'thumbnail': 'https://cdn.example.test/thumbnail.jpg',
        'thumbnails': [
            {
                'url': 'https://cdn.example.test/thumbnail.jpg',
                'width': 800,
                'height': 443,
            }
        ],
        'categories': ['Example Category', 'Chinese Porn'],
        'tags': ['Example Tag', 'Beautiful Girl'],
        'uploader': 'chineseav',
        'upload_date': '20261126',
        'timestamp': 1795688293,
        'duration': 11.0,
        'music': None,
        'formats': FORMATS,
    }
    extract_formats.assert_called_once_with(
        PLAYLIST,
        'https://cdn.example.test/playlist.m3u8?token=a&b=1',
        'mp4',
        entry_protocol='m3u8_native',
        m3u8_id='hls',
        video_id='example-video',
    )


def test_extracts_embed_url_and_itemprop_metadata_fallbacks(ydl):
    webpage = """
        <div class="video entry-content">
            <meta content="/media/fallback.m3u8" itemprop="embedUrl">
            <meta itemprop="name" content="Fallback title">
            <meta itemprop="description" content="Fallback description">
            <meta itemprop="thumbnailUrl" content="https://cdn.example.test/fallback.jpg">
        </div>
    """

    info, extract_formats = extract(ydl, webpage)

    assert info['title'] == 'Fallback title'
    assert info['description'] == 'Fallback description'
    assert info['thumbnail'] == 'https://cdn.example.test/fallback.jpg'
    assert extract_formats.call_args.args[1] == 'https://chineseav.net/media/fallback.m3u8'


def test_rejects_page_without_playlist(ydl):
    with pytest.raises(ExtractorError, match='No HLS playlist URL found'):
        extract(ydl, '<div class="entry-content"><iframe src="/embed/123"></iframe></div>')


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://chineseav.net/example-video/', True),
        ('https://www.chineseav.net/example-video?foo=bar', True),
        ('https://chineseav.net/', False),
        ('https://example.com/example-video/', False),
    ],
)
def test_valid_url(url, expected):
    assert ChineseAVIE.suitable(url) is expected
