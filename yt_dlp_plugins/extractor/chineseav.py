import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import (
    ExtractorError,
    clean_html,
    extract_attributes,
    float_or_none,
    get_element_by_attribute,
    get_element_html_by_class,
    int_or_none,
    parse_duration,
    unified_strdate,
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

        m3u8_doc, urlh = self._download_webpage_handle(
            m3u8_url,
            video_id,
            note='Downloading m3u8 information',
            errnote='Failed to download m3u8 information',
        )
        formats, subtitles = self._parse_m3u8_formats_and_subtitles(
            m3u8_doc,
            urlh.url,
            'mp4',
            entry_protocol='m3u8_native',
            m3u8_id='hls',
            video_id=video_id,
        )
        if subtitles:
            self._report_ignoring_subs('HLS')

        duration = parse_duration(self._html_search_meta(['duration', 'video:duration'], webpage, default=None))
        if duration is None and '#EXT-X-ENDLIST' in m3u8_doc:
            segment_durations = [
                float_or_none(value) for value in re.findall(r'^#EXTINF:([0-9.]+)', m3u8_doc, flags=re.MULTILINE)
            ]
            duration = round(sum(value for value in segment_durations if value is not None), 3) or None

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

        categories = []
        tags = []
        video_tags = get_element_html_by_class('video-tags', webpage) or ''
        for element, content in re.findall(r'(<a\b[^>]*>)(.*?)</a>', video_tags, flags=re.DOTALL | re.IGNORECASE):
            attributes = extract_attributes(element)
            label = attributes.get('title') or clean_html(content)
            href = attributes.get('href') or ''
            if not label:
                continue
            if '/category/' in href:
                categories.append(label)
            elif '/tag/' in href:
                tags.append(label)

        author = get_element_by_attribute('itemprop', 'author', entry_content) or ''
        upload_date = self._html_search_meta('article:published_time', webpage, default=None) or self._html_search_meta(
            'uploadDate', entry_content, default=None
        )

        return {
            'id': video_id,
            'title': self._og_search_title(webpage, default=None)
            or self._html_search_meta('name', entry_content, 'title', default=None),
            'description': self._og_search_description(webpage, default=None)
            or self._html_search_meta('description', entry_content, default=None),
            'thumbnail': thumbnail,
            'thumbnails': thumbnails,
            'categories': categories or None,
            'tags': tags or None,
            'uploader': self._html_search_meta('name', author, default=None),
            'upload_date': unified_strdate(upload_date),
            'timestamp': unified_timestamp(upload_date),
            'duration': duration,
            'music': None,
            'formats': formats,
        }
