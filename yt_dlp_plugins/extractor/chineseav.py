import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import (
    ExtractorError,
    extract_attributes,
    get_element_html_by_class,
    int_or_none,
    unified_timestamp,
    urljoin,
)


class ChineseAVIE(InfoExtractor):
    _VALID_URL = r'https?://(?:www\.)?chineseav\.net/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)
        entry_content = get_element_html_by_class('entry-content', webpage) or ''

        m3u8_url = None
        for element in re.findall(r'<(?:iframe|meta)\b[^>]*>', entry_content, flags=re.IGNORECASE):
            attributes = extract_attributes(element)
            if re.match(r'<iframe\b', element, flags=re.IGNORECASE):
                candidate = attributes.get('src')
            elif attributes.get('itemprop') == 'embedUrl':
                candidate = attributes.get('content')
            else:
                continue

            if candidate and '.m3u8' in candidate.lower():
                m3u8_url = urljoin(url, candidate)
                break

        if not m3u8_url:
            raise ExtractorError('No HLS playlist URL found', expected=True, video_id=video_id)

        thumbnail = self._og_search_thumbnail(webpage, default=None) or self._html_search_meta(
            'thumbnailUrl', entry_content, default=None
        )
        thumbnails = None
        if thumbnail:
            width = height = None
            current_image = None
            for element in re.findall(r'<meta\b[^>]*>', webpage, flags=re.IGNORECASE):
                attributes = extract_attributes(element)
                property_name = attributes.get('property') or attributes.get('name')
                if property_name == 'og:image':
                    current_image = attributes.get('content')
                elif current_image == thumbnail and property_name == 'og:image:width':
                    width = int_or_none(attributes.get('content'))
                elif current_image == thumbnail and property_name == 'og:image:height':
                    height = int_or_none(attributes.get('content'))

            thumbnails = [
                {
                    'url': thumbnail,
                    'width': width,
                    'height': height,
                }
            ]

        return {
            'id': video_id,
            'title': self._og_search_title(webpage, default=None)
            or self._html_search_meta('name', entry_content, 'title', default=None),
            'description': self._og_search_description(webpage, default=None)
            or self._html_search_meta('description', entry_content, default=None),
            'thumbnail': thumbnail,
            'thumbnails': thumbnails,
            'timestamp': unified_timestamp(self._html_search_meta('article:published_time', webpage, default=None)),
            'formats': self._extract_m3u8_formats(
                m3u8_url, video_id, 'mp4', entry_protocol='m3u8_native', m3u8_id='hls'
            ),
        }
