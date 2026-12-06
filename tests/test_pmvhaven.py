import json
from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.pmvhaven import PMVHavenIE

URL = 'https://pmvhaven.com/video/example-video'


def add_nuxt_value(data, value):
    index = len(data)
    data.append(None)
    if isinstance(value, list):
        data[index] = [add_nuxt_value(data, item) for item in value]
    elif isinstance(value, dict):
        data[index] = {key: add_nuxt_value(data, item) for key, item in value.items()}
    else:
        data[index] = value
    return index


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
    nuxt_data = ['https://cdn.example.test/video.mp4?ignored=1', 42, 'https://cdn.example.test/video.mp4']
    add_nuxt_value(
        nuxt_data,
        {
            '_id': '6b154a4f21a73c9fb0dff3e1',
            'videoUrl': 'https://cdn.example.test/video.mp4',
            'contentCategory': ['pmv'],
            'tags': ['Blowjob', 'Cumshot', 'Bbc'],
            'uploader': 'datapamnt',
            'uploadDate': '2026-12-06T17:09:31.093Z',
            'duration': '5:51',
            'durationSeconds': 351,
            'music': [
                {'artist': 'Example Artist', 'song': 'First Song'},
                {'artist': 'Another Artist', 'song': 'Second Song'},
            ],
        },
    )
    info = extract(ydl, webpage(nuxt_data))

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
        'categories': ['pmv'],
        'tags': ['Blowjob', 'Cumshot', 'Bbc'],
        'uploader': 'datapamnt',
        'upload_date': '20261206',
        'duration': 351,
        'music': [
            {'artist': 'Example Artist', 'song': 'First Song'},
            {'artist': 'Another Artist', 'song': 'Second Song'},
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
