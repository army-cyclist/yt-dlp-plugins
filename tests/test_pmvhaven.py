import json
from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.pmvhaven import PMVHavenIE

URL = 'https://pmvhaven.com/video/example-video'


def webpage(nuxt_data, title='<title>Page title &amp; more</title>'):
    return f"""
        <html><head>
            {title}
            <meta property="og:title" content="Open Graph title">
            <meta property="og:description" content="Example description">
            <meta property="og:image" content="https://cdn.example.test/thumbnail.jpg">
            <meta property="og:image:width" content="1280">
            <meta property="og:image:height" content="720">
        </head><body>
            <script type="application/json" id="__NUXT_DATA__">{json.dumps(nuxt_data)}</script>
        </body></html>
    """


def extract(ydl, html):
    extractor = PMVHavenIE(ydl)
    with patch.object(extractor, '_download_webpage', return_value=html):
        return extractor._real_extract(URL)


def test_extracts_mp4_and_prefers_page_title(ydl):
    info = extract(
        ydl,
        webpage(['https://cdn.example.test/video.mp4?ignored=1', 42, 'https://cdn.example.test/video.mp4']),
    )

    assert info == {
        'id': 'example-video',
        'title': 'Page title & more',
        'description': 'Example description',
        'thumbnail': 'https://cdn.example.test/thumbnail.jpg',
        'thumbnails': [
            {
                'url': 'https://cdn.example.test/thumbnail.jpg',
                'width': 1280,
                'height': 720,
            }
        ],
        'url': 'https://cdn.example.test/video.mp4',
        'ext': 'mp4',
    }


def test_resolves_relative_mp4_and_uses_open_graph_title_fallback(ydl):
    info = extract(ydl, webpage(['/media/video.mp4'], title=''))

    assert info['title'] == 'Open Graph title'
    assert info['url'] == 'https://pmvhaven.com/media/video.mp4'


def test_rejects_nuxt_data_without_mp4(ydl):
    with pytest.raises(ExtractorError, match='No MP4 video URL found'):
        extract(ydl, webpage(['https://cdn.example.test/video.m3u8']))


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://pmvhaven.com/video/example-video', True),
        ('https://www.pmvhaven.com/video/example-video/?foo=bar', True),
        ('https://pmvhaven.com/video/', False),
        ('https://pmvhaven.com/example-video', False),
    ],
)
def test_valid_url(url, expected):
    assert PMVHavenIE.suitable(url) is expected
