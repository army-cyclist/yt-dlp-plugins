import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, int_or_none, parse_duration, unified_strdate, urljoin


def _resolve_nuxt_value(data, value):
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(data):
        value = data[value]
    if isinstance(value, list):
        return [_resolve_nuxt_value(data, item) for item in value]
    if isinstance(value, dict):
        return {key: _resolve_nuxt_value(data, item) for key, item in value.items()}
    return value


class PMVHavenIE(InfoExtractor):
    _VALID_URL = r'https?://(?:www\.)?pmvhaven\.com/video/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)
        nuxt_json = self._search_regex(
            r'<script\b[^>]*\bid=(["\'])__NUXT_DATA__\1[^>]*>(?P<data>.*?)</script\s*>',
            webpage,
            'Nuxt data',
            flags=re.DOTALL | re.IGNORECASE,
            group='data',
        )
        nuxt_data = self._parse_json(nuxt_json, video_id)
        if not isinstance(nuxt_data, list):
            raise ExtractorError('Invalid Nuxt data: expected a list', video_id=video_id)

        video_url = next(
            (item for item in nuxt_data if isinstance(item, str) and item.endswith('.mp4')),
            None,
        )
        if video_url is None:
            raise ExtractorError('No MP4 video URL found', expected=True, video_id=video_id)

        video_data = next(
            (
                item
                for item in nuxt_data
                if isinstance(item, dict) and _resolve_nuxt_value(nuxt_data, item.get('videoUrl')) == video_url
            ),
            None,
        )

        def video_value(key):
            if video_data is None:
                return None
            return _resolve_nuxt_value(nuxt_data, video_data.get(key))

        duration = video_value('durationSeconds')
        if duration is None:
            duration = parse_duration(video_value('duration'))

        title = self._html_search_regex(
            r'<title[^>]*>(?P<title>.*?)</title\s*>',
            webpage,
            'title',
            flags=re.DOTALL | re.IGNORECASE,
            group='title',
            default=None,
            fatal=False,
        )

        thumbnail = self._og_search_thumbnail(webpage, default=None)
        thumbnails = None
        if thumbnail:
            thumbnails = [
                {
                    'url': thumbnail,
                    'width': int_or_none(self._og_search_property('image:width', webpage, default=None)),
                    'height': int_or_none(self._og_search_property('image:height', webpage, default=None)),
                }
            ]

        return {
            'id': video_id,
            'title': title or self._og_search_title(webpage, default=None),
            'description': self._og_search_description(webpage, default=None),
            'thumbnail': thumbnail,
            'thumbnails': thumbnails,
            'categories': video_value('contentCategory'),
            'tags': video_value('tags'),
            'uploader': video_value('uploader'),
            'upload_date': unified_strdate(video_value('uploadDate')),
            'duration': duration,
            'music': video_value('music'),
            'url': urljoin(url, video_url),
            'ext': 'mp4',
        }
