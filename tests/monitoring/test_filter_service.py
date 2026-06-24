from monitoring.services.filter_service import build_fingerprint, match_keywords


def test_match_keywords_uses_title_and_summary_without_duplicates():
    result = match_keywords("台风登陆", "台风将带来暴雨", ["台风", "暴雨", "高温"])
    assert result == ["台风", "暴雨"]


def test_build_fingerprint_ignores_spacing_and_punctuation():
    first = build_fingerprint("台风“海燕”即将登陆！")
    second = build_fingerprint("台风 海燕 即将登陆")
    assert first == second
