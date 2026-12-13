from saksasto.checks import html_ok


def test_html_balance():
    assert html_ok("<main><ul><li>a<li>b</ul><p>x</main>") == []
    assert html_ok("<main><div><span>x</div></main>")
    assert html_ok("<main><img src=x><br></main>") == []
