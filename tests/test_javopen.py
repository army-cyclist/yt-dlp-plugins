import base64
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from yt_dlp.aes import aes_cbc_encrypt_bytes
from yt_dlp.networking.exceptions import HTTPError
from yt_dlp.utils import ExtractorError

from yt_dlp_plugins.extractor.javopen import JavOpenIE

URL = 'https://javopen.co/video/example-video/'
EMBED_URL = 'https://streamdesi.example/e/abc123-hhb'
API_URL = 'https://streamdesi.example/api/'
PLAYLIST_URL = 'https://cdn.example.test/playlist.m3u8'
FORMATS = [{'url': PLAYLIST_URL, 'format_id': 'hls'}]
PLAYLIST = """#EXTM3U
#EXT-X-TARGETDURATION:10
#EXTINF:9.5,
0000.ts
#EXTINF:1.5,
0001.ts
#EXT-X-ENDLIST
"""
CONFIG = {
    'apx': base64.b64encode(b'https://streamdesi.example/api-config/').decode(),
    'kaken': 'test-kaken',
    '__ts': '1234567890',
    '__nc': 'test-nc',
    '__sg': 'test-sg',
}
SOURCES = {
    'title': 'Embed title',
    'sources': [{'file': PLAYLIST_URL, 'type': 'hls', 'label': 'Original'}],
    'tracks': [{'file': 'https://cdn.example.test/captions.vtt', 'label': 'English', 'kind': 'captions'}],
}


def aaencode(payload):
    digits = {
        '0': '(c^_^o)',
        '1': '(ﾟΘﾟ)',
        '2': '((o^_^o) - (ﾟΘﾟ))',
        '3': '(o^_^o)',
        '4': '(ﾟｰﾟ)',
        '5': '((ﾟｰﾟ) + (ﾟΘﾟ))',
        '6': '((o^_^o) +(o^_^o))',
        '7': '((ﾟｰﾟ) + (o^_^o))',
    }
    terms = '+'.join('(ﾟДﾟ)[ﾟεﾟ]+' + '+'.join(digits[digit] for digit in f'{ord(char):03o}') for char in payload)
    return f"ﾟωﾟﾉ=1;(ﾟДﾟ) ['_'] ( (ﾟДﾟ) ['_'] (ﾟεﾟ+(ﾟДﾟ)[ﾟoﾟ]+{terms}+(ﾟДﾟ)[ﾟoﾟ]) (ﾟΘﾟ)) ('_');"


def encrypt(text):
    plaintext = text.encode()
    plaintext += bytes([16 - len(plaintext) % 16] * (16 - len(plaintext) % 16))
    salt = bytes(range(16))
    key = hashlib.pbkdf2_hmac(
        'sha256', f'V8xK2mP9qR4wT6yA3bN7cJ5dF1gH0eL{CONFIG["__ts"]}{CONFIG["__nc"]}'.encode(), salt, 10000, dklen=48
    )
    return base64.b64encode(salt + aes_cbc_encrypt_bytes(plaintext, key[:32], key[32:48])).decode()


WEBPAGE = f"""
    <html><head>
        <meta property="og:title" content="Open Graph title">
        <meta property="og:description" content="Example description">
        <meta property="og:image" content="https://cdn.example.test/thumbnail.jpg">
        <meta property="og:image:width" content="400">
        <meta property="og:image:height" content="300">
    </head><body>
        <div id="sys-data-vault" style="display:none;">
            <div class="sys-render-point" id="renderPoint"></div>
            <textarea id="raw-payload" style="display:none;">{base64.b64encode(f'<IFRAME SRC="{EMBED_URL}" FRAMEBORDER=0 allowfullscreen></IFRAME>'.encode()).decode()}</textarea>
        </div>
        <div class="video-details">
            <span class="date">Published on October 29, 2026 by <a class="post-author" href="https://javopen.co/author/admin/">JAV Open</a></span>
            <span class="meta"><span class="meta-info">Category</span> <a href="https://javopen.co/categories/asia-uncensored/" rel="tag">Asia Uncensored</a></span>
            <span class="meta"><span class="meta-info">Tag</span> <a href="https://javopen.co/tag/example/" rel="tag">Example Tag</a></span>
        </div>
    </body></html>
"""
CONFIG_JS = ';'.join(f"window.{key}='{value}'" for key, value in CONFIG.items()) + ';'
EMBED_PAGE = f'<html><body><script type="text/javascript">{aaencode(CONFIG_JS)}</script></body></html>'


def extract(ydl, webpage=WEBPAGE, embed_page=EMBED_PAGE, response=None):
    extractor = JavOpenIE(ydl)

    def download_webpage(url, *args, **kwargs):
        if kwargs.get('data') is not None:
            assert kwargs['data'] == CONFIG['kaken'].encode()
            assert kwargs['headers']['X-Ts'] == CONFIG['__ts']
            assert kwargs['headers']['X-Nc'] == CONFIG['__nc']
            assert kwargs['headers']['X-Sg'] == CONFIG['__sg']
            assert url == API_URL
            return response if response is not None else encrypt(json.dumps(SOURCES))
        return embed_page if url == EMBED_URL else webpage

    def download_playlist(url, *args, **kwargs):
        assert url == PLAYLIST_URL
        return PLAYLIST, SimpleNamespace(url=url)

    with (
        patch.object(extractor, '_download_webpage', side_effect=download_webpage),
        patch.object(extractor, '_download_webpage_handle', side_effect=download_playlist),
        patch.object(extractor, '_parse_m3u8_formats_and_subtitles', return_value=(FORMATS, {})) as extract_formats,
    ):
        info = extractor._real_extract(URL)
    return info, extract_formats


def test_extracts_embed_sources_and_metadata(ydl):
    info, extract_formats = extract(ydl)

    assert info == {
        'id': 'example-video',
        'title': 'Embed title',
        'description': 'Example description',
        'thumbnail': 'https://cdn.example.test/thumbnail.jpg',
        'thumbnails': [
            {
                'url': 'https://cdn.example.test/thumbnail.jpg',
                'width': 400,
                'height': 300,
            }
        ],
        'categories': ['Asia Uncensored'],
        'tags': ['Example Tag'],
        'uploader': 'JAV Open',
        'upload_date': '20261029',
        'timestamp': 1793232000,
        'duration': 11.0,
        'music': None,
        'formats': FORMATS,
        'subtitles': {'English': [{'url': 'https://cdn.example.test/captions.vtt', 'ext': 'vtt'}]},
        'http_headers': {'Referer': EMBED_URL},
    }
    extract_formats.assert_called_once_with(
        PLAYLIST,
        PLAYLIST_URL,
        'mp4',
        entry_protocol='m3u8_native',
        m3u8_id='hls',
        video_id='example-video',
    )


def test_accepts_plaintext_sources_response(ydl):
    info, _ = extract(ydl, response=json.dumps(SOURCES))

    assert info['title'] == 'Embed title'
    assert info['formats'] == FORMATS


def test_rejects_page_without_embed_payload(ydl):
    with pytest.raises(ExtractorError, match='embed payload'):
        extract(ydl, webpage='<html><body><p>No video here</p></body></html>')


def test_reports_unavailable_when_cdn_blocks_playlist(ydl):
    extractor = JavOpenIE(ydl)
    response = Mock(status=451, reason='Unavailable For Legal Reasons')
    error = ExtractorError('Failed to download m3u8 information: HTTP Error 451', cause=HTTPError(response))

    def download_webpage(url, *args, **kwargs):
        if kwargs.get('data') is not None:
            return encrypt(json.dumps(SOURCES))
        return EMBED_PAGE if url == EMBED_URL else WEBPAGE

    with (
        patch.object(extractor, '_download_webpage', side_effect=download_webpage),
        patch.object(extractor, '_download_webpage_handle', side_effect=error),
        pytest.raises(ExtractorError, match=r'This video is unavailable \(HTTP Error 451'),
    ):
        extractor._real_extract(URL)


@pytest.mark.parametrize(
    ('url', 'expected'),
    [
        ('https://javopen.co/video/example-video/', True),
        ('https://www.javopen.co/video/example-video?foo=bar', True),
        ('https://javopen.co/video/', False),
        ('https://javopen.co/example-video/', False),
    ],
)
def test_valid_url(url, expected):
    assert JavOpenIE.suitable(url) is expected
