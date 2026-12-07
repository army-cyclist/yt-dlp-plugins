def test_extractors_are_discovered_by_yt_dlp(ydl):
    assert ydl.get_info_extractor('ChineseAV').IE_NAME == 'ChineseAV'
    assert ydl.get_info_extractor('JavOpen').IE_NAME == 'JavOpen'
    assert ydl.get_info_extractor('PMVHaven').IE_NAME == 'PMVHaven'
    assert ydl.get_info_extractor('XChina').IE_NAME == 'XChina'
    assert ydl.get_info_extractor('HuangGuo').IE_NAME == 'HuangGuo'
    assert ydl.get_info_extractor('HuangGuoSeries').IE_NAME == 'HuangGuoSeries'
    assert ydl.get_info_extractor('Jav18').IE_NAME == 'Jav18'
