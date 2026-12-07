import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import (
    ExtractorError,
    clean_html,
    extract_attributes,
    parse_duration,
    unified_strdate,
    unified_timestamp,
    urljoin,
)

# The playlist endpoints under /uploads/ reject requests without the browser
# Sec-Fetch headers hls.js sends, so they are sent with every request
# (playlists, AES-128 key and CDN segments all accept them).
_HEADERS = {
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
}


class HuangGuoIE(InfoExtractor):
    _VALID_URL = r'https?://(?:www\.)?huangguo\.video/video/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)

        hls_url = self._search_regex(
            r'data-hls\s*=\s*"(?P<url>[^"]+)"', webpage, 'HLS manifest URL', group='url', default=None
        )
        if hls_url is None:
            raise ExtractorError('No HLS manifest URL found', expected=True, video_id=video_id)
        hls_url = urljoin(url, hls_url)

        formats = self._extract_m3u8_formats(
            hls_url, video_id, 'mp4', entry_protocol='m3u8_native', m3u8_id='hls', headers=_HEADERS
        )

        title = clean_html(
            self._search_regex(
                r'<h1[^>]*>(.*?)</h1\s*>', webpage, 'title', default=None, flags=re.DOTALL | re.IGNORECASE
            )
        )
        thumbnail = self._og_search_thumbnail(webpage, default=None) or urljoin(
            url, self._search_regex(r'data-poster\s*=\s*"([^"]+)"', webpage, 'poster', default=None)
        )

        # The video's own tags are the a.plot-tag links; the sidebar tag cloud lacks the class
        tags = []
        for element in re.findall(r'<a\b[^>]*>.*?</a\s*>', webpage, flags=re.DOTALL | re.IGNORECASE):
            if 'plot-tag' in (extract_attributes(element).get('class') or ''):
                tags.append(clean_html(element))

        duration = parse_duration(
            self._search_regex(r'<span\s+class="badge">(\d+:\d+(?::\d+)?)</span>', webpage, 'duration', default=None)
        )

        # div.uploader-row holds the year and month (e.g. "2026年12月"), the 发布
        # stat item the month and day (e.g. "12-07"); combined they give the date
        year = self._search_regex(
            r'class="uploader-row".*?(\d{4})\s*年', webpage, 'upload year', default=None, flags=re.DOTALL
        )
        month_day = self._search_regex(
            r'<span>发布</span><span[^>]*>(\d{1,2}-\d{1,2})</span>', webpage, 'upload date', default=None
        )
        date_text = f'{year}-{month_day}' if year and month_day else None

        return {
            'id': video_id,
            'title': title or self._og_search_title(webpage, default=None),
            'description': self._og_search_description(webpage, default=None),
            'thumbnail': thumbnail,
            'tags': tags or None,
            'upload_date': unified_strdate(date_text),
            'timestamp': unified_timestamp(date_text),
            'duration': duration,
            'formats': formats,
            'http_headers': _HEADERS,
        }
