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


class XChinaIE(InfoExtractor):
    _VALID_URL = r'https?://(?:[\w-]+\.)?xchina\.co/video/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)

        player_tag = self._search_regex(
            r'(<div\b[^>]*\bid="video-player"[^>]*>)', webpage, 'video player', flags=re.IGNORECASE
        )
        player = extract_attributes(player_tag)
        source_url = urljoin(url, player.get('data-src'))
        if not source_url:
            raise ExtractorError('No video source found', expected=True, video_id=video_id)

        if '.m3u8' in source_url:
            formats, hls_subtitles = self._extract_m3u8_formats_and_subtitles(
                source_url, video_id, 'mp4', entry_protocol='m3u8_native', m3u8_id='hls'
            )
        else:
            formats, hls_subtitles = [{'url': source_url, 'ext': 'mp4'}], {}

        subtitles = {}
        self._merge_subtitles(hls_subtitles, target=subtitles)
        storyboards = None
        vtt_url = urljoin(url, player.get('data-vtt'))
        if vtt_url:
            vtt_doc = self._download_webpage(
                vtt_url,
                video_id,
                note='Downloading VTT data',
                errnote='Failed to download VTT data',
                fatal=False,
            )
            if vtt_doc:
                # Image sprite references mark the VTT as a storyboard rather than subtitles
                if '#xywh=' in vtt_doc:
                    storyboards = [{'url': vtt_url, 'ext': 'vtt'}]
                else:
                    subtitles.setdefault('und', []).append({'url': vtt_url, 'ext': 'vtt'})

        json_ld = next(
            (
                item
                for item in self._yield_json_ld(webpage, video_id, fatal=False)
                if item.get('@type') == 'VideoObject'
            ),
            {},
        )

        title = None
        heading = self._search_regex(
            r'<h1[^>]*>(.*?)</h1\s*>', webpage, 'title', default=None, flags=re.DOTALL | re.IGNORECASE
        )
        if heading is not None:
            title = clean_html(re.sub(r'<span\b[^>]*>.*?</span\s*>', '', heading, flags=re.DOTALL | re.IGNORECASE))

        categories = []
        uploaders = []
        for element in re.findall(r'<a\b[^>]*>.*?</a\s*>', webpage, flags=re.DOTALL | re.IGNORECASE):
            href = extract_attributes(element).get('href') or ''
            if '/video-category/' in href:
                categories.append(clean_html(element))
            elif '/video-series/' in href:
                uploaders.append(clean_html(element))

        thumbnail = self._og_search_thumbnail(webpage, default=None) or urljoin(url, player.get('data-poster'))
        thumbnails = None
        if thumbnail is not None:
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
            'description': self._og_search_description(webpage, default=None) or json_ld.get('description'),
            'thumbnail': thumbnail,
            'thumbnails': thumbnails,
            'categories': list(dict.fromkeys(category for category in categories if category)) or None,
            'tags': None,
            'uploader': next((uploader for uploader in uploaders if uploader), None),
            'upload_date': unified_strdate(json_ld.get('uploadDate')),
            'timestamp': unified_timestamp(json_ld.get('uploadDate')),
            'duration': parse_duration(json_ld.get('duration')),
            'music': None,
            'formats': formats,
            'subtitles': subtitles or None,
            'storyboards': storyboards,
        }
