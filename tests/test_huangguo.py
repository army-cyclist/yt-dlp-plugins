from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.huangguo import _HEADERS, HuangGuoIE

URL = 'https://huangguo.video/video/eqqba7hxq'
M3U8_URL = 'https://huangguo.video/uploads/content/video/12881/master.m3u8'
FORMATS = [{'url': M3U8_URL, 'format_id': 'hls'}]

WEBPAGE = """
    <html><head>
        <meta property="og:title" content="母姐攻略红豆版 · 第2集 · 黄果剧场">
        <meta property="og:description" content="《母姐攻略红豆版 · 第2集》是黄果剧场的连续剧，由创作者出品，标签乱伦、长辈。">
        <meta property="og:image" content="https://huangguo.video/uploads/lib/series/2630/cover.webp?v=1">
    </head><body>
        <div class="player-shell has-scrub-sprite" data-hg-player data-content-id="12881"
            data-hls="/uploads/content/video/12881/master.m3u8"
            data-poster="/uploads/lib/series/2630/cover.webp?v=1">
            <video id="hg-player" playsinline></video>
        </div>
        <div class="info">
            <div class="info-left">
                <div class="badges">
                    <span class="badge">连续剧</span>
                    <span class="badge">第2集</span>
                    <span class="badge">2:58</span>
                    <span class="badge">SD/HD/FHD</span>
                </div>
                <h1 class="gallery-title">母姐攻略红豆版 · 第2集</h1>
                <div class="uploader-row">2026年12月</div>
                <div class="tag-row">
                    <a class="plot-tag" href="/videos?tags=8">乱伦</a>
                    <a class="plot-tag" href="/videos?tags=68">长辈</a>
                </div>
            </div>
            <div class="info-right">
                <div class="stat-item"><span>播放</span><span class="num">1.7K</span></div>
                <div class="stat-item"><span>发布</span><span class="num">12-07</span></div>
            </div>
        </div>
        <ul><li><a href="/videos?tags=68">长辈</a></li></ul>
    </body></html>
"""


def extract(ydl, webpage=WEBPAGE):
    extractor = HuangGuoIE(ydl)

    with (
        patch.object(extractor, '_download_webpage', return_value=webpage),
        patch.object(extractor, '_extract_m3u8_formats', return_value=FORMATS) as extract_formats,
    ):
        info = extractor._real_extract(URL)
    return info, extract_formats


def test_extracts_video_and_metadata(ydl):
    info, extract_formats = extract(ydl)

    assert info == {
        'id': 'eqqba7hxq',
        'title': '母姐攻略红豆版 · 第2集',
        'description': '《母姐攻略红豆版 · 第2集》是黄果剧场的连续剧，由创作者出品，标签乱伦、长辈。',
        'thumbnail': 'https://huangguo.video/uploads/lib/series/2630/cover.webp?v=1',
        'tags': ['乱伦', '长辈'],
        'upload_date': '20261207',
        'timestamp': 1796601600,
        'duration': 178,
        'formats': FORMATS,
        'http_headers': _HEADERS,
    }
    extract_formats.assert_called_once_with(
        M3U8_URL, 'eqqba7hxq', 'mp4', entry_protocol='m3u8_native', m3u8_id='hls', headers=_HEADERS
    )


def test_rejects_page_without_hls_url(ydl):
    with pytest.raises(ExtractorError, match='No HLS manifest URL found'):
        extract(ydl, webpage='<html><body><p>No video here</p></body></html>')


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://huangguo.video/video/eqqba7hxq', True),
        ('https://www.huangguo.video/video/eqqba7hxq/?foo=bar', True),
        ('https://huangguo.video/video/', False),
        ('https://huangguo.video/series/0oqf8vgg', False),
        ('https://example.com/video/eqqba7hxq', False),
    ],
)
def test_valid_url(url, expected):
    assert HuangGuoIE.suitable(url) is expected
