from unittest.mock import patch

import pytest
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.huangguo import _HEADERS, HuangGuoIE, HuangGuoSeriesIE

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


EN_URL = 'https://en.huangguo.video/video/eqqba7hxq'
EN_WEBPAGE = """
    <html><head>
        <meta property="og:title" content="&quot;Mother and Sister&quot; Guide: Red Bean Edition · Episode 2 · Huangguo Theater">
        <meta property="og:description" content="English description">
    </head><body>
        <div class="player-shell" data-hg-player data-content-id="12881"
            data-hls="/uploads/content/video/12881/master.m3u8">
            <video id="hg-player" playsinline></video>
        </div>
        <div class="badges">
            <span class="badge">Series</span>
            <span class="badge">Episode 2</span>
            <span class="badge">2:58</span>
        </div>
        <h1 class="gallery-title">&quot;Mother and Sister&quot; Guide: Red Bean Edition · Episode 2</h1>
        <div class="uploader-row">Dec 2026</div>
        <div class="stat-item"><span>Publish</span><span class="num">12-07</span></div>
    </body></html>
"""


def test_extracts_english_page_metadata(ydl):
    extractor = HuangGuoIE(ydl)

    with (
        patch.object(extractor, '_download_webpage', return_value=EN_WEBPAGE),
        patch.object(extractor, '_extract_m3u8_formats', return_value=FORMATS),
    ):
        info = extractor._real_extract(EN_URL)

    assert info['id'] == 'eqqba7hxq'
    assert info['title'] == '"Mother and Sister" Guide: Red Bean Edition · Episode 2'
    assert info['upload_date'] == '20261207'
    assert info['duration'] == 178


def test_rejects_page_without_hls_url(ydl):
    with pytest.raises(ExtractorError, match='No HLS manifest URL found'):
        extract(ydl, webpage='<html><body><p>No video here</p></body></html>')


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://huangguo.video/video/eqqba7hxq', True),
        ('https://www.huangguo.video/video/eqqba7hxq/?foo=bar', True),
        ('https://en.huangguo.video/video/eqqba7hxq', True),
        ('https://huangguo.video/video/', False),
        ('https://huangguo.video/series/0oqf8vgg', False),
        ('https://example.com/video/eqqba7hxq', False),
    ],
)
def test_valid_url(url, expected):
    assert HuangGuoIE.suitable(url) is expected


SERIES_URL = 'https://huangguo.video/series/0oqf8vgg'
SERIES_WEBPAGE = """
    <html><head>
        <meta property="og:title" content="母姐攻略红豆版 · 黄果剧场">
        <meta property="og:description" content="《母姐攻略红豆版》是黄果剧场的连续剧，由创作者出品，标签乱伦、长辈。">
    </head><body>
        <h1 class="font-display text-2xl">母姐攻略红豆版</h1>
        <a class="btn-primary focus-ring" href="/video/eqpu53dxv">开始观看</a>
        <div class="series-ep-grid" data-episode-list data-order="desc">
            <a href="/video/eqqrgblxl" class="series-ep-chip focus-ring has-vip" title="第3集 · 3:34">
                <span class="series-ep-chip-text">3</span>
                <span class="series-ep-mark is-vip">VIP</span>
            </a>
            <a href="/video/eqqba7hxq" class="series-ep-chip focus-ring" title="第2集 · 2:58">
                <span class="series-ep-chip-text">2</span>
            </a>
            <a href="/video/eqpu53dxv" class="series-ep-chip focus-ring" title="第1集 · 3:48">
                <span class="series-ep-chip-text">1</span>
            </a>
        </div>
    </body></html>
"""


def extract_series(ydl, webpage=SERIES_WEBPAGE):
    extractor = HuangGuoSeriesIE(ydl)

    with patch.object(extractor, '_download_webpage', return_value=webpage):
        return extractor._real_extract(SERIES_URL)


def test_extracts_series_playlist(ydl):
    info = extract_series(ydl)

    assert info['_type'] == 'playlist'
    assert info['id'] == '0oqf8vgg'
    assert info['title'] == '母姐攻略红豆版'
    assert info['description'] == '《母姐攻略红豆版》是黄果剧场的连续剧，由创作者出品，标签乱伦、长辈。'
    # The grid lists episodes newest first; entries are re-sorted ascending
    assert [(entry['_type'], entry['ie_key'], entry['url']) for entry in info['entries']] == [
        ('url', 'HuangGuo', 'https://huangguo.video/video/eqpu53dxv'),
        ('url', 'HuangGuo', 'https://huangguo.video/video/eqqba7hxq'),
        ('url', 'HuangGuo', 'https://huangguo.video/video/eqqrgblxl'),
    ]


def test_rejects_series_without_episodes(ydl):
    with pytest.raises(ExtractorError, match='No episodes found'):
        extract_series(ydl, webpage='<html><body><h1>Empty series</h1></body></html>')


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://huangguo.video/series/0oqf8vgg', True),
        ('https://www.huangguo.video/series/0oqf8vgg/?foo=bar', True),
        ('https://en.huangguo.video/series/0oqf8vgg', True),
        ('https://huangguo.video/series/', False),
        ('https://huangguo.video/video/eqqba7hxq', False),
        ('https://example.com/series/0oqf8vgg', False),
    ],
)
def test_series_valid_url(url, expected):
    assert HuangGuoSeriesIE.suitable(url) is expected
