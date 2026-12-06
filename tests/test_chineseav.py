from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.chineseav import ChineseAVIE

URL = 'https://chineseav.net/example-video/'
FORMATS = [{'url': 'https://cdn.example.test/playlist.m3u8', 'format_id': 'hls'}]


def extract(ydl, webpage):
    extractor = ChineseAVIE(ydl)
    with (
        patch.object(extractor, '_download_webpage', return_value=webpage),
        patch.object(extractor, '_extract_m3u8_formats', return_value=FORMATS) as extract_formats,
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
                <iframe src="https://cdn.example.test/playlist.m3u8?token=a&amp;b=1"></iframe>
            </div>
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
        'timestamp': 1795688293,
        'formats': FORMATS,
    }
    extract_formats.assert_called_once_with(
        'https://cdn.example.test/playlist.m3u8?token=a&b=1',
        'example-video',
        'mp4',
        entry_protocol='m3u8_native',
        m3u8_id='hls',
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
    assert extract_formats.call_args.args[:2] == ('https://chineseav.net/media/fallback.m3u8', 'example-video')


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
