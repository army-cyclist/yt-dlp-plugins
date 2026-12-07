import json
from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.xchina import XChinaIE

URL = 'https://en.xchina.co/video/abc123def45'
M3U8_URL = 'https://en.xchina.co/hls/abc123def45/master.m3u8'
VTT_URL = 'https://r2.xchina.download/thumbs/abc123def45/thumbs.vtt'
FORMATS = [{'url': M3U8_URL, 'format_id': 'hls'}]
SUBTITLE_VTT = """WEBVTT

00:00:01.000 --> 00:00:04.000
Example subtitle line
"""
STORYBOARD_VTT = """WEBVTT

00:00:00.000 --> 00:00:02.000
sprite_001.webp#xywh=0,0,240,135
"""

WEBPAGE = f"""
    <html><head>
        <meta property="og:title" content="Example Video Title (ID-5201) - 爱豆传媒 - xChina">
        <meta property="og:description" content="Example description">
        <meta property="og:image" content="https://r2.xchina.download/cover/abc123def45_cn.webp">
        <script type="application/ld+json">{
    json.dumps(
        {
            '@context': 'https://schema.org',
            '@type': 'VideoObject',
            'identifier': 'abc123def45',
            'name': 'ID-5201 Example Video Title',
            'description': 'JSON-LD description',
            'thumbnailUrl': 'https://r2.xchina.download/cover/abc123def45_cn.webp',
            'uploadDate': '2026-11-08T02:21:43+08:00',
            'duration': 'PT39M32S',
        }
    )
}</script>
    </head><body>
        <div id="player-box">
            <div id="video-player" class="h-full w-full" data-src="/hls/abc123def45/master.m3u8"
                data-poster="https://r2.xchina.download/cover/abc123def45_cn.webp"
                data-vtt="{VTT_URL}"></div>
        </div>
        <h1 class="mt-4 text-xl font-bold">Example Video Title <span class="text-base font-normal text-subtle">ID-5201</span></h1>
        <dl>
            <dt>Series</dt>
            <dd><a href="/video-category/cn">Chinese</a> <span>›</span> <a href="/video-series/78">爱豆传媒</a></dd>
        </dl>
    </body></html>
"""


def extract(ydl, webpage=WEBPAGE, vtt_doc=SUBTITLE_VTT):
    extractor = XChinaIE(ydl)

    def download_webpage(url, *args, **kwargs):
        return vtt_doc if url == VTT_URL else webpage

    with (
        patch.object(extractor, '_download_webpage', side_effect=download_webpage),
        patch.object(extractor, '_extract_m3u8_formats_and_subtitles', return_value=(FORMATS, {})) as extract_formats,
    ):
        info = extractor._real_extract(URL)
    return info, extract_formats


def test_extracts_video_and_subtitles(ydl):
    info, extract_formats = extract(ydl)

    assert info == {
        'id': 'abc123def45',
        'title': 'Example Video Title',
        'description': 'Example description',
        'thumbnail': 'https://r2.xchina.download/cover/abc123def45_cn.webp',
        'thumbnails': [
            {
                'url': 'https://r2.xchina.download/cover/abc123def45_cn.webp',
                'width': None,
                'height': None,
            }
        ],
        'categories': ['Chinese'],
        'tags': None,
        'uploader': '爱豆传媒',
        'upload_date': '20261108',
        'timestamp': 1794075703,
        'duration': 2372,
        'music': None,
        'formats': FORMATS,
        'subtitles': {'und': [{'url': VTT_URL, 'ext': 'vtt'}]},
        'storyboards': None,
    }
    extract_formats.assert_called_once_with(M3U8_URL, 'abc123def45', 'mp4', entry_protocol='m3u8_native', m3u8_id='hls')


def test_detects_sprite_vtt_as_storyboard(ydl):
    info, _ = extract(ydl, vtt_doc=STORYBOARD_VTT)

    assert info['subtitles'] is None
    assert info['storyboards'] == [{'url': VTT_URL, 'ext': 'vtt'}]


def test_rejects_page_without_video_source(ydl):
    with pytest.raises(ExtractorError, match='video player'):
        extract(ydl, webpage='<html><body><p>No video here</p></body></html>')


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://en.xchina.co/video/abc123def45', True),
        ('https://en.xchina.co/video/abc123def45/?foo=bar', True),
        ('https://xchina.co/video/abc123def45', True),
        ('https://en.xchina.co/video/', False),
        ('https://example.com/video/abc123def45', False),
    ],
)
def test_valid_url(url, expected):
    assert XChinaIE.suitable(url) is expected
