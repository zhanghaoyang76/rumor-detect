from monitoring.services.content_cleaning_service import (
    clean_article_html,
    is_complete_weather_statement,
    is_navigation_noise,
)


NOISE = (
    "审图号：GS（2021）6952号 历史列表 卫星 雷达 风场 测距 "
    "超强台风(Super TY) 强台风(STY) 台风(TY) "
    "强热带风暴(STS) 热带风暴(TS) 热带低压(TD)"
)


def test_detects_map_legend_and_navigation_noise():
    assert is_navigation_noise(NOISE)


def test_complete_weather_statement_requires_semantic_claim():
    assert is_complete_weather_statement(
        "未来三天广东部分地区可能出现强降雨，并伴有雷电和短时大风。"
    )
    assert not is_complete_weather_statement(NOISE)
    assert not is_complete_weather_statement("受副热带高压影响，")
    assert not is_complete_weather_statement("台风 暴雨 雷达 卫星")


def test_html_cleaner_removes_navigation_and_keeps_article_paragraph():
    html = """
    <html>
      <body>
        <nav>首页 历史列表 卫星 雷达 风场 测距</nav>
        <div class="map-legend">超强台风(Super TY) 强台风(STY) 台风(TY)</div>
        <article>
          <p>审图号：GS（2021）6952号</p>
          <p>未来三天广东部分地区可能出现强降雨，并伴有雷电和短时大风。</p>
        </article>
        <footer>版权信息 下载 分享</footer>
      </body>
    </html>
    """

    text = clean_article_html(html, "article")

    assert "未来三天广东" in text
    assert "审图号" not in text
    assert "Super TY" not in text
