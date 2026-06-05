from src.ingestion.log_simulator import generate_logs
from src.parsing.drain_parser import DrainParser


def test_drain_extracts_templates(cfg):
    logs, _ = generate_logs(cfg)
    parser = DrainParser(cfg)
    parsed = parser.parse_frame(logs)

    assert "template_id" in parsed.columns
    assert "template" in parsed.columns
    catalog = parser.template_catalog()
    # Drain3 should collapse thousands of lines into a small template set.
    assert 0 < len(catalog) < len(logs)


def test_same_message_same_template(cfg):
    parser = DrainParser(cfg)
    a = parser.parse_message("User session 123 authenticated successfully")
    b = parser.parse_message("User session 999 authenticated successfully")
    assert a["template_id"] == b["template_id"]
