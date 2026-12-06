import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, urljoin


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

        title = self._html_search_regex(
            r'<title[^>]*>(?P<title>.*?)</title\s*>',
            webpage,
            'title',
            flags=re.DOTALL | re.IGNORECASE,
            group='title',
            default=None,
            fatal=False,
        )

        return {
            'id': video_id,
            'title': title or self._og_search_title(webpage, default=None),
            'description': self._og_search_description(webpage, default=None),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'url': urljoin(url, video_url),
            'ext': 'mp4',
        }
