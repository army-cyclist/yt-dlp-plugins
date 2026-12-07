import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import (
    ExtractorError,
    clean_html,
    extract_attributes,
    float_or_none,
    get_element_html_by_class,
    unified_strdate,
    unified_timestamp,
    urljoin,
)

# The HLS CDN (s7.hshdkshd.com) rejects requests that do not send a browser
# User-Agent, so it is sent with every request (page, playlist and segments).
_USER_AGENT = (
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'
)


class Jav18IE(InfoExtractor):
    _VALID_URL = r'https?://(?:www\.)?18jav\.tv/videos/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        headers = {'User-Agent': _USER_AGENT}
        webpage = self._download_webpage(url, video_id, headers=headers)

        m3u8_url = self._search_regex(r'var\s+hlsUrl\s*=\s*"([^"]+)"', webpage, 'HLS URL', fatal=False)
        if not m3u8_url:
            raise ExtractorError('No HLS URL found', expected=True, video_id=video_id)
        m3u8_url = urljoin(url, m3u8_url)

        m3u8_doc, urlh = self._download_webpage_handle(
            m3u8_url,
            video_id,
            note='Downloading m3u8 information',
            errnote='Failed to download m3u8 information',
            headers=headers,
        )
        formats, subtitles = self._parse_m3u8_formats_and_subtitles(
            m3u8_doc,
            urlh.url,
            'mp4',
            entry_protocol='m3u8_native',
            m3u8_id='hls',
            video_id=video_id,
            headers=headers,
        )
        if subtitles:
            self._report_ignoring_subs('HLS')

        duration = None
        if '#EXT-X-ENDLIST' in m3u8_doc:
            segment_durations = [
                float_or_none(value) for value in re.findall(r'^#EXTINF:([0-9.]+)', m3u8_doc, flags=re.MULTILINE)
            ]
            duration = round(sum(value for value in segment_durations if value is not None), 3) or None

        # The video's own categories and tags live in div.video-info (the
        # h5.tags links); the sidebar tag cloud is ignored.
        categories = []
        tags = []
        video_info = get_element_html_by_class('video-info', webpage) or ''
        for element, content in re.findall(r'(<a\b[^>]*>)(.*?)</a>', video_info, flags=re.DOTALL | re.IGNORECASE):
            attributes = extract_attributes(element)
            label = attributes.get('title') or clean_html(content)
            href = attributes.get('href') or ''
            if not label:
                continue
            if '/categories/' in href:
                categories.append(label)
            elif '/tags/' in href:
                tags.append(label)

        info_header = get_element_html_by_class('info-header', webpage) or ''
        upload_date = self._search_regex(r'(\d{4}-\d{2}-\d{2})', info_header, 'upload date', default=None)

        return {
            'id': video_id,
            'title': self._og_search_title(webpage, default=None),
            'description': self._og_search_description(webpage, default=None),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'categories': categories or None,
            'tags': tags or None,
            'upload_date': unified_strdate(upload_date),
            'timestamp': unified_timestamp(upload_date),
            'duration': duration,
            'formats': formats,
            'http_headers': headers,
        }
