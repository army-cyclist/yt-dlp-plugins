import pytest
from yt_dlp import YoutubeDL


@pytest.fixture
def ydl():
    with YoutubeDL({'quiet': True}) as downloader:
        yield downloader
