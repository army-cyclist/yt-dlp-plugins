import base64
import hashlib
import re

from yt_dlp.aes import aes_cbc_decrypt_bytes
from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.networking.exceptions import HTTPError
from yt_dlp.utils import (
    PACKED_CODES_RE,
    ExtractorError,
    clean_html,
    decode_packed_codes,
    extract_attributes,
    float_or_none,
    get_element_by_attribute,
    int_or_none,
    unified_strdate,
    unified_timestamp,
    urljoin,
)

# Values taken by the kaomoji variables in a standard aaencode preamble, after the
# final `(ﾟｰﾟ)+=(ﾟΘﾟ)` increment: (ﾟΘﾟ)=(o^_^o)/(o^_^o)=1, (ﾟｰﾟ)=3+1=4,
# (o^_^o)=3^3^3=3 and (c^_^o)=0^3^3=0.
_AAENCODE_ATOMS = {
    '(ﾟΘﾟ)': 1,
    '(ﾟｰﾟ)': 4,
    '(o^_^o)': 3,
    '(c^_^o)': 0,
}


def _evaluate_aaencode_term(term):
    term = term.strip()
    if term == '(ﾟДﾟ)[ﾟεﾟ]':
        return '\\'
    if term == '(ﾟДﾟ)[ﾟoﾟ]':
        return '"'
    expression = term
    for atom, value in _AAENCODE_ATOMS.items():
        expression = expression.replace(atom, str(value))
    if not re.fullmatch(r'[\d\s()+\-^]+', expression):
        raise ExtractorError(f'Unsupported aaencode term: {term}', expected=True)
    return str(eval(expression, {'__builtins__': {}}, {}))  # noqa: S307


def _unescape_js_string(escaped):
    def unescape(match):
        sequence = match.group(1)
        if sequence.startswith(('x', 'u')):
            return chr(int(sequence[1:], 16))
        if sequence[0] in '01234567':
            return chr(int(sequence, 8))
        return {'0': '\0', 'n': '\n', 'r': '\r', 't': '\t'}.get(sequence, sequence)

    return re.sub(r'\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|[0-7]{1,3}|.)', unescape, escaped)


def _decode_aaencode(script):
    # aaencode wraps its payload as Function('return "<octal-escaped payload>"')()
    terms_start = script.find('(ﾟεﾟ')
    if terms_start < 0:
        raise ExtractorError('Invalid aaencoded script: no payload', expected=True)
    start = script.find('(ﾟДﾟ)[ﾟoﾟ]+', terms_start)
    end = script.rfind('+(ﾟДﾟ)[ﾟoﾟ]')
    if start < 0 or end <= start:
        raise ExtractorError('Invalid aaencoded script: no payload bounds', expected=True)

    terms, depth, current = [], 0, ''
    for char in script[start + len('(ﾟДﾟ)[ﾟoﾟ]+') : end]:
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
        if char == '+' and depth == 0:
            terms.append(current)
            current = ''
        else:
            current += char
    terms.append(current)

    escaped = ''.join(_evaluate_aaencode_term(term) for term in terms)
    return _unescape_js_string(escaped)


def _decrypt_sources(response, key_material):
    if response.lstrip().startswith('{'):
        return response
    encrypted = base64.b64decode(response)
    key = hashlib.pbkdf2_hmac('sha256', key_material.encode(), encrypted[:16], 10000, dklen=48)
    decrypted = aes_cbc_decrypt_bytes(encrypted[16:], key[:32], key[32:48])
    return decrypted[: -decrypted[-1]].decode('utf-8')


class JavOpenIE(InfoExtractor):
    _VALID_URL = r'https?://(?:www\.)?javopen\.co/video/(?P<id>[^/?#]+)/?(?:[?#].*)?$'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)

        payload = self._search_regex(
            r'<textarea\b[^>]*\bid=(["\'])raw-payload\1[^>]*>(?P<data>[^<]*)</textarea\s*>',
            webpage,
            'embed payload',
            flags=re.DOTALL | re.IGNORECASE,
            group='data',
        )
        iframe_html = base64.b64decode(re.sub(r'\s', '', payload)).decode('utf-8', 'ignore')
        iframe = re.search(r'<iframe\b[^>]*>', iframe_html, flags=re.IGNORECASE)
        embed_url = extract_attributes(iframe.group(0)).get('src') if iframe else None
        if not embed_url:
            raise ExtractorError('No embed URL found', expected=True, video_id=video_id)
        embed_url = urljoin(url, embed_url)

        embed_page = self._download_webpage(
            embed_url,
            video_id,
            note='Downloading embed page',
            headers={'Referer': url},
        )
        config: dict[str, str] = {}
        required = ('apx', 'kaken', '__ts', '__nc', '__sg')
        for script in re.findall(r'<script[^>]*>(ﾟωﾟﾉ.*?)</script\s*>', embed_page, flags=re.DOTALL):
            try:
                decoded = _decode_aaencode(script)
            except ExtractorError:
                continue
            unpacked = decode_packed_codes(decoded) if re.search(PACKED_CODES_RE, decoded) else decoded
            for name, _, value in re.findall(r'window\.(\w+)=([\"\'])(.*?)\2', unpacked):
                config.setdefault(name, value)
            if all(config.get(key) for key in required):
                break
        if not all(config.get(key) for key in required):
            raise ExtractorError('No embed configuration found', expected=True, video_id=video_id)

        api_url = base64.b64decode(config['apx']).decode('utf-8').replace('-config', '')
        response = self._download_webpage(
            api_url,
            video_id,
            note='Downloading video sources',
            data=config['kaken'].encode(),
            headers={
                'Content-Type': 'text/plain',
                'Referer': embed_url,
                'X-Ts': config['__ts'],
                'X-Nc': config['__nc'],
                'X-Sg': config['__sg'],
            },
        )
        sources_data = self._parse_json(
            _decrypt_sources(response, f'V8xK2mP9qR4wT6yA3bN7cJ5dF1gH0eL{config["__ts"]}{config["__nc"]}'),
            video_id,
        )

        formats = []
        subtitles = {}
        m3u8_doc = None
        for source in sources_data.get('sources') or []:
            file_url = source.get('file')
            if not file_url:
                continue
            if source.get('type') == 'hls' or '.m3u8' in file_url:
                try:
                    m3u8_doc, urlh = self._download_webpage_handle(
                        file_url,
                        video_id,
                        note='Downloading m3u8 information',
                        errnote='Failed to download m3u8 information',
                    )
                except ExtractorError as error:
                    # The CDN refuses to serve taken-down videos; report it as an expected unavailability
                    if isinstance(error.cause, HTTPError) and error.cause.status in (403, 404, 451):
                        raise ExtractorError(
                            f'This video is unavailable (HTTP Error {error.cause.status}: {error.cause.reason})',
                            expected=True,
                            video_id=video_id,
                        ) from error
                    raise
                hls_formats, hls_subtitles = self._parse_m3u8_formats_and_subtitles(
                    m3u8_doc,
                    urlh.url,
                    'mp4',
                    entry_protocol='m3u8_native',
                    m3u8_id='hls',
                    video_id=video_id,
                )
                formats.extend(hls_formats)
                self._merge_subtitles(hls_subtitles, target=subtitles)
            else:
                formats.append({'url': file_url, 'ext': 'mp4'})
        if not formats:
            raise ExtractorError('No video sources found', expected=True, video_id=video_id)

        for track in sources_data.get('tracks') or []:
            if track.get('file'):
                subtitles.setdefault(track.get('label') or 'und', []).append({'url': track['file'], 'ext': 'vtt'})

        duration = None
        if m3u8_doc and '#EXT-X-ENDLIST' in m3u8_doc:
            segment_durations = [
                float_or_none(value) for value in re.findall(r'^#EXTINF:([0-9.]+)', m3u8_doc, flags=re.MULTILINE)
            ]
            duration = round(sum(value for value in segment_durations if value is not None), 3) or None

        categories = []
        tags = []
        for label, content in re.findall(
            r'<span class="meta-info">([^<]*)</span>(.*?)</span>', webpage, flags=re.DOTALL | re.IGNORECASE
        ):
            links = [
                clean_html(link) for link in re.findall(r'<a\b[^>]*>.*?</a>', content, flags=re.DOTALL | re.IGNORECASE)
            ]
            if label == 'Category':
                categories.extend(link for link in links if link)
            elif label == 'Tag':
                tags.extend(link for link in links if link)

        thumbnail = self._og_search_thumbnail(webpage, default=None) or sources_data.get('poster') or None
        thumbnails = None
        if thumbnail is not None:
            thumbnails = [
                {
                    'url': thumbnail,
                    'width': int_or_none(self._og_search_property('image:width', webpage, default=None)),
                    'height': int_or_none(self._og_search_property('image:height', webpage, default=None)),
                }
            ]

        upload_date = self._search_regex(
            r'Published on\s+([^<]+?)\s+by\b', webpage, 'upload date', default=None, flags=re.IGNORECASE
        )

        return {
            'id': video_id,
            'title': sources_data.get('title') or self._og_search_title(webpage, default=None),
            'description': self._og_search_description(webpage, default=None),
            'thumbnail': thumbnail,
            'thumbnails': thumbnails,
            'categories': categories or None,
            'tags': tags or None,
            'uploader': clean_html(get_element_by_attribute('class', 'post-author', webpage)),
            'upload_date': unified_strdate(upload_date),
            'timestamp': unified_timestamp(upload_date),
            'duration': duration,
            'music': None,
            'formats': formats,
            'subtitles': subtitles or None,
            'http_headers': {'Referer': embed_url},
        }
