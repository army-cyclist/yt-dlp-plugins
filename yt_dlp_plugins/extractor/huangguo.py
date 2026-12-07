import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import (
    ExtractorError,
    clean_html,
    extract_attributes,
    int_or_none,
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
    _VALID_URL = r'https?://(?:[\w-]+\.)?huangguo\.video/video/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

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

        # div.uploader-row holds the year and month ("2026年12月" / "Dec 2026"), the
        # 发布/Publish stat item the month and day ("12-07"); combined they give the date
        year = self._search_regex(
            r'class="uploader-row"[^>]*>.*?(\d{4})', webpage, 'upload year', default=None, flags=re.DOTALL
        )
        month_day = self._search_regex(
            r'<span>(?:发布|Publish)</span><span[^>]*>(\d{1,2}-\d{1,2})</span>',
            webpage,
            'upload date',
            default=None,
            flags=re.IGNORECASE,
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


class HuangGuoSeriesIE(InfoExtractor):
    _VALID_URL = r'https?://(?:[\w-]+\.)?huangguo\.video/series/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

    def _real_extract(self, url):
        series_id = self._match_id(url)
        webpage = self._download_webpage(url, series_id)

        # The episode grid lists a.series-ep-chip links newest first; re-sort ascending
        episodes = []
        for element in re.findall(r'<a\b[^>]*>.*?</a\s*>', webpage, flags=re.DOTALL | re.IGNORECASE):
            attributes = extract_attributes(element)
            if 'series-ep-chip' not in (attributes.get('class') or '').split():
                continue
            href = attributes.get('href')
            if not href:
                continue
            number = int_or_none(
                self._search_regex(
                    r'class="series-ep-chip-text"[^>]*>\s*(\d+)', element, 'episode number', default=None
                )
            )
            episodes.append((number, urljoin(url, href)))
        if not episodes:
            raise ExtractorError('No episodes found', expected=True, video_id=series_id)
        episodes.sort(key=lambda episode: (episode[0] is None, episode[0] or 0))

        entries = [self.url_result(episode_url, HuangGuoIE) for _, episode_url in episodes]

        title = clean_html(
            self._search_regex(
                r'<h1[^>]*>(.*?)</h1\s*>', webpage, 'series title', default=None, flags=re.DOTALL | re.IGNORECASE
            )
        )

        return self.playlist_result(
            entries,
            series_id,
            title or self._og_search_title(webpage, default=None),
            description=self._og_search_description(webpage, default=None),
        )
