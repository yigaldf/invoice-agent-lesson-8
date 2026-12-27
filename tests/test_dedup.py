from invoice_agent.dedup import dedup_key, normalize_supplier


def test_quotes_and_spaces_do_not_split_a_supplier():
    assert normalize_supplier('נטקום תקשורת בע"מ') == normalize_supplier("נטקום  תקשורת בעמ")
    assert normalize_supplier("CloudNova, Inc.") == normalize_supplier("cloudnova inc")


def test_tax_id_wins_over_name():
    assert dedup_key("514738293", "שם אחר", "88123") == dedup_key("514738293", 'נטקום', " 88123 ")


def test_no_tax_id_falls_back_to_name():
    assert dedup_key(None, "CloudNova Inc.", "inv-77812") == ("name:cloudnova inc", "INV-77812")
