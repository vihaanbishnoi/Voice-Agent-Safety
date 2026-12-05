from src.reporting.dashboard import write_dashboard


def test_transcript_cannot_break_out_of_json_script_element(tmp_path):
    target = tmp_path / 'report.html'
    write_dashboard([{'session_id':'</script><script>alert(1)</script>'}],target)
    html = target.read_text(encoding='utf-8')
    assert '</script><script>alert(1)' not in html
    assert '\\u003c/script\\u003e' in html
    assert 'e.textContent=text' in html
